import io

import pymupdf
import pytest
from docx import Document
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from backend import main
from backend.files import extract
from backend.model import analyze


def test_semantic():
    result = analyze(["Тестирование программ", "Excel"], "Проверяю качество приложений.")
    assert result["items"][0]["kind"] == "similar"
    assert result["score"] == 50


def test_negation():
    assert analyze(["Docker"], "Не использовал Docker.")["items"][0]["kind"] == "check"


def test_substring():
    assert analyze(["Java"], "JavaScript")["items"][0]["kind"] != "mention"


def test_docx():
    document = Document()
    document.add_table(rows=1, cols=1).cell(0, 0).text = "Вела учёт в 1С"
    raw = io.BytesIO()
    document.save(raw)
    assert "учёт" in extract("cv.docx", raw.getvalue())


def test_pdf():
    doc = pymupdf.open()
    doc.new_page().insert_text((50, 50), "Python developer")
    assert "Python" in extract("cv.pdf", doc.tobytes())


@pytest.mark.parametrize("filename,content", [("cv.exe", b"text"), ("cv.pdf", b"broken"),
                                               ("cv.txt", b" "), ("cv.docx", bytes(5242881))])
def test_bad_files(filename, content):
    with pytest.raises(ValueError):
        extract(filename, content)


def test_lifecycle(tmp_path, monkeypatch):
    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setattr(main, "engine", engine)
    with TestClient(main.app) as c:
        demo = c.get("/api/workspace").json()
        assert len(demo["jobs"]) == 4 and len(demo["profiles"]) == 13
        cred = {"name": "Проверка", "password": "test-profile-local"}
        assert c.post("/api/auth/register", json=cred).status_code == 200
        assert not c.get("/api/workspace").json()["profiles"]
        job = {"title": "Бухгалтер", "requirements": ["Excel"]}
        assert c.put("/api/jobs/1", json=job).status_code == 404
        jid = c.post("/api/jobs", json=job).json()["id"]
        body = "3 года. Веду учёт в Excel."
        raw = c.post("/api/read", files={"file": ("file.txt", body.encode())}).json()
        assert raw["years"] == "3 года"
        p = c.post(f"/api/jobs/{jid}/profiles", json={**raw, "name": "Анна", "role": "Бухгалтер"})
        pid = p.json()["id"]
        assert c.get("/api/workspace").json()["profiles"][0]["result"]["score"] == 100
        assert c.patch(f"/api/profiles/{pid}", json={"stage": "Интервью"}).is_success
        assert c.put(f"/api/jobs/{jid}", json={**job, "requirements": ["Docker"]}).is_success
        c.post("/api/logout")
        assert c.patch(f"/api/profiles/{pid}", json={"stage": "Новый"}).status_code == 404
        assert c.post("/api/auth/login", json={**cred, "password": "wrongword"}).status_code == 401
        assert c.post("/api/auth/login", json=cred).is_success
        saved = c.get("/api/workspace").json()["profiles"][0]
        assert saved["result"]["score"] == 0 and len(saved["history"]) == 2
    engine.dispose()
