"""HTTP API and transactional local storage for Forma."""
from contextlib import asynccontextmanager
import os
import secrets
import time
from typing import Annotated, Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import JSON, Column, ForeignKey, Integer, String, create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Session

from .demo import DEMO
from .files import experience, extract
from .model import ROOT, VERSION, analyze

database = os.getenv("DATABASE_URL", f"sqlite:///{ROOT / '.local' / 'forma.db'}")
engine = create_engine(database)
hasher = PasswordHasher()
tokens = {}


class Base(DeclarativeBase):
    pass


class Account(Base):
    __tablename__ = "accounts"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    password = Column(String)


class Job(Base):
    __tablename__ = "jobs"
    id = Column(Integer, primary_key=True)
    owner = Column(ForeignKey("accounts.id"), index=True)
    title = Column(String)
    requirements = Column(JSON)


class Profile(Base):
    __tablename__ = "profiles"
    id = Column(Integer, primary_key=True)
    job = Column(ForeignKey("jobs.id"), index=True)
    name = Column(String)
    role = Column(String)
    years = Column(String)
    stage = Column(String)
    body = Column(String)
    result = Column(JSON)
    history = Column(JSON)
    created = Column(Integer)


def seed(db):
    user = Account(name="Демо")
    db.add(user)
    db.flush()
    for title, requirements, rows in DEMO:
        job = Job(owner=user.id, title=title, requirements=requirements)
        db.add(job)
        db.flush()
        for index, (name, role, years, stage, body) in enumerate(rows):
            created = int(time.time()) - (index + 1) * 86400
            db.add(Profile(job=job.id, name=name, role=role, years=years, stage=stage,
                           body=body, result=analyze(requirements, body), created=created,
                           history=[{"stage": stage, "at": created}]))
    db.commit()


@asynccontextmanager
async def startup(app):
    (ROOT / ".local").mkdir(exist_ok=True)
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        if not db.scalar(select(Account).where(Account.name == "Демо")):
            seed(db)
        # Recompute old results once, keeping the original text and stage history.
        for profile, job in db.execute(select(Profile, Job).join(Job)):
            if profile.result.get("version") != VERSION:
                try:
                    profile.result = analyze(job.requirements, profile.body)
                except ValueError:
                    # A legacy document consisting only of metadata has no evidence.
                    profile.result = dict(version=VERSION, score=0, items=[
                        dict(term=t, kind="missing", fragment="", similarity=0)
                        for t in job.requirements])
        db.commit()
    yield


app = FastAPI(title="Forma", lifespan=startup)


def session():
    with Session(engine, expire_on_commit=False) as db:
        yield db


DB = Annotated[Session, Depends(session)]


def account(request: Request, db: DB):
    token = request.cookies.get("forma")
    if not token:
        return db.scalar(select(Account).where(Account.name == "Демо"))
    user, until = tokens.get(token, (None, 0))
    if time.time() >= until:
        raise HTTPException(401, "Сеанс завершён. Войдите снова.")
    return db.get(Account, user)


User = Annotated[Account, Depends(account)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class Credentials(BaseModel):
    name: Title
    password: str = Field(min_length=8, max_length=128)


class Vacancy(BaseModel):
    title: Title
    requirements: list[Title] = Field(min_length=1, max_length=20)


class Candidate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: Title
    role: Title
    years: str = Field(default="", max_length=35)
    body: str = Field(min_length=5, max_length=30000)


class Stage(BaseModel):
    stage: Literal["Новый", "На рассмотрении", "Интервью", "В резерве"]


@app.post("/api/auth/{action}")
def auth(action: Literal["login", "register"], data: Credentials, db: DB, response: Response, request: Request):
    user = db.scalar(select(Account).where(Account.name == data.name))
    if action == "register":
        if user:
            raise HTTPException(409, "Имя уже занято.")
        user = Account(name=data.name, password=hasher.hash(data.password))
        db.add(user)
        try:
            db.commit()
        except IntegrityError:
            raise HTTPException(409, "Имя уже занято.")
    else:
        try:
            if not user or not user.password or not hasher.verify(user.password, data.password):
                raise VerifyMismatchError()
        except VerifyMismatchError:
            raise HTTPException(401, "Проверьте имя и пароль.")
    tokens.pop(request.cookies.get("forma"), None)
    token = secrets.token_urlsafe(32)
    tokens[token] = (user.id, time.time() + 43200)
    response.set_cookie("forma", token, httponly=True, samesite="strict", max_age=43200)
    return {"ok": True}


@app.post("/api/logout")
def logout(request: Request, response: Response):
    tokens.pop(request.cookies.get("forma"), None)
    response.delete_cookie("forma")
    return {"ok": True}


def owned(db, user, job_id):
    job = db.get(Job, job_id)
    if not job or job.owner != user.id:
        raise HTTPException(404, "Вакансия не найдена.")
    return job


@app.get("/api/workspace")
def workspace(db: DB, user: User, response: Response):
    response.headers["Cache-Control"] = "no-store"
    jobs = db.scalars(select(Job).where(Job.owner == user.id).order_by(Job.id)).all()
    profiles = db.scalars(select(Profile).join(Job).where(Job.owner == user.id)
                          .order_by(Profile.created.desc(), Profile.id.desc())).all()
    return dict(name=user.name, demo=user.password is None, jobs=jobs, profiles=profiles)


@app.post("/api/jobs")
@app.put("/api/jobs/{job_id}")
def save_job(data: Vacancy, db: DB, user: User, job_id: int | None = None):
    job = owned(db, user, job_id) if job_id else Job(owner=user.id)
    terms = list(dict.fromkeys(data.requirements))
    if job_id and job.requirements != terms:
        for p in db.scalars(select(Profile).where(Profile.job == job_id)):
            try:
                p.result = analyze(terms, p.body)
            except ValueError as exc:
                raise HTTPException(422, str(exc))
    job.title, job.requirements = data.title, terms
    db.add(job)
    db.commit()
    return {"id": job.id}


@app.post("/api/read")
def read(file: UploadFile, user: User):
    try:
        body = extract(file.filename or "", file.file.read(5 * 1024**2 + 1))
        return {"body": body, "years": experience(body)}
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@app.post("/api/jobs/{job_id}/profiles")
def add(job_id: int, data: Candidate, db: DB, user: User):
    job = owned(db, user, job_id)
    try:
        result = analyze(job.requirements, data.body)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    now = int(time.time())
    p = Profile(job=job_id, name=data.name, role=data.role, body=data.body,
                years=data.years or experience(data.body), stage="Новый", created=now,
                history=[{"stage": "Новый", "at": now}], result=result)
    db.add(p)
    db.commit()
    return {"id": p.id}


@app.patch("/api/profiles/{profile_id}")
def change(profile_id: int, data: Stage, db: DB, user: User):
    profile = db.get(Profile, profile_id)
    if not profile:
        raise HTTPException(404, "Отклик не найден.")
    owned(db, user, profile.job)
    if profile.stage != data.stage:
        profile.stage = data.stage
        profile.history = [*profile.history, {"stage": data.stage, "at": int(time.time())}]
        db.commit()
    return {"id": profile.id}


dist = ROOT / "frontend" / "dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
