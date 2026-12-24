import { useState, useEffect, type FormEvent } from "react";
import { createRoot } from "react-dom/client";
import * as Dialog from "@radix-ui/react-dialog";
import {
  IconPlus,
  IconSearch,
  IconX,
  IconPencil,
  IconLogout,
  IconChevronRight,
  IconAdjustmentsHorizontal,
  IconUpload,
  IconUsers,
} from "@tabler/icons-react";
import "@fontsource-variable/manrope";
import "./style.css";
import { api, type Workspace, type Job, stages } from "./api";
import { Avatar, Details } from "./Details";

const screens = ["Подбор", "Вакансии", "Аналитика"];
const titles = ["Дневник подбора", "Вакансии", "Аналитика"];
const forms = {
  add: "Загрузить резюме",
  job: "Новая вакансия",
  edit: "Изменить вакансию",
  login: "Вход",
  register: "Создать аккаунт",
};
type Form = keyof typeof forms;
function App() {
  const [data, setData] = useState<Workspace>(),
    [page, setPage] = useState(0),
    [jobId, setJob] = useState(0),
    [selected, setSelected] = useState(0);
  const [query, search] = useState(""),
    [sort, order] = useState("date"),
    [stage, filter] = useState(""),
    [showFilter, toggle] = useState(false);
  const [modal, open] = useState<Form>(),
    [error, fail] = useState(""),
    [busy, wait] = useState(false),
    [body, text] = useState(""),
    [years, experience] = useState("");
  const [mobile, drill] = useState(false);
  const [, updateFavorites] = useState(0);
  useEffect(() => {
    if (mobile && window.innerWidth <= 900) window.scrollTo(0, 0);
  }, [mobile]);
  async function refresh() {
    setData(await api("workspace"));
  }
  async function run(action: () => Promise<void>) {
    wait(true);
    fail("");
    try {
      await action();
    } catch (e) {
      fail(
        e instanceof TypeError
          ? "Нет связи с приложением. Проверьте запуск сервера."
          : (e as Error).message,
      );
    } finally {
      wait(false);
    }
  }
  useEffect(() => {
    void run(refresh);
  }, []);
  function pick(id: number) {
    setJob(id);
    search("");
    filter("");
    setSelected(0);
    drill(false);
    toggle(false);
  }
  function show(mode: Form | undefined) {
    fail("");
    text("");
    experience("");
    open(mode);
  }
  async function leave() {
    await api("logout", {});
    pick(0);
    setPage(0);
    await refresh();
  }
  if (!data)
    return (
      <div className="loading">
        {error ? (
          <>
            <p>{error}</p>
            <button onClick={() => run(leave)}>Вернуться в деморежим</button>
          </>
        ) : (
          "Загружаем отклики…"
        )}
      </div>
    );
  const job = data.jobs.find((j) => j.id === jobId) ?? data.jobs[0];
  const profiles = data.profiles.filter((p) => p.job === job?.id);
  const list = profiles.filter(
    (p) =>
      (!stage ||
        p.stage === stage ||
        (stage === "star" &&
          localStorage.getItem("forma-favorite-" + p.id) === "1")) &&
      [p.name, p.role, p.body]
        .join(" ")
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  );
  if (sort === "score") list.sort((a, b) => b.result.score - a.result.score);
  if (sort === "name") list.sort((a, b) => a.name.localeCompare(b.name, "ru"));
  const active = list.find((p) => p.id === selected) ?? list[0];
  const auth = modal === "login" || modal === "register";
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget)) as Record<
      string,
      string
    >;
    run(async () => {
      if (auth) {
        await api("auth/" + modal, f);
        pick(0);
        setPage(0);
      } else if (modal === "add") {
        const created = await api("jobs/" + job.id + "/profiles", {
          ...f,
          body,
          years,
        });
        pick(job.id);
        setSelected(created.id);
        drill(true);
        setPage(0);
      } else {
        const editing = modal === "edit";
        const result = await api(
          editing ? "jobs/" + job.id : "jobs",
          {
            title: f.title,
            requirements: f.terms
              .split(/[,\n]/)
              .map((s) => s.trim())
              .filter(Boolean),
          },
          editing ? "PUT" : "POST",
        );
        pick(result.id);
        setPage(0);
      }
      await refresh();
      show(undefined);
    });
  }
  function jobRow(j: Job) {
    const count = data!.profiles.filter((p) => p.job === j.id).length;
    return (
      <section className="job row" key={j.id}>
        <button
          className="plain grow"
          onClick={() => {
            pick(j.id);
            setPage(0);
          }}
        >
          <div>
            <h3>{j.title}</h3>
            <p>{j.requirements.join(" · ")}</p>
          </div>
        </button>
        <span className="row">
          <IconUsers size={18} />
          {count}
        </span>
        <button
          aria-label={"Изменить " + j.title}
          onClick={() => {
            pick(j.id);
            show("edit");
          }}
        >
          <IconPencil size={18} />
        </button>
        <button
          aria-label={"Открыть " + j.title}
          onClick={() => {
            pick(j.id);
            setPage(0);
          }}
        >
          <IconChevronRight size={18} />
        </button>
      </section>
    );
  }
  return (
    <>
      <header>
        <div className="wrap row">
          <div className="brand row">
            <i />
            Forma
          </div>
          <nav className="row">
            {screens.map((s, i) => (
              <button
                className="plain"
                aria-pressed={page === i}
                key={s}
                onClick={() => {
                  setPage(i);
                  drill(false);
                }}
              >
                {s}
              </button>
            ))}
          </nav>
          <div className="row account">
            {data.demo ? (
              <>
                <span className="demo">Демо-данные</span>
                <button onClick={() => show("login")}>Войти</button>
              </>
            ) : (
              <>
                <span>{data.name}</span>
                <button aria-label="Выйти" onClick={() => run(leave)}>
                  <IconLogout size={18} />
                </button>
              </>
            )}
          </div>
        </div>
      </header>
      <main className="wrap">
        <div className="toolbar row">
          <h1>{titles[page]}</h1>
          {job && page !== 1 && (
            <select
              aria-label="Вакансия"
              value={job.id}
              onChange={(e) => pick(Number(e.target.value))}
            >
              {data.jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title}
                </option>
              ))}
            </select>
          )}
          <button
            className="primary"
            onClick={() => show(page === 1 || !job ? "job" : "add")}
          >
            <IconPlus size={19} />
            {page === 1 || !job ? "Новая вакансия" : "Загрузить резюме"}
          </button>
        </div>
        {error && !modal && (
          <div role="alert">
            {error}
            <button onClick={() => run(leave)}>В деморежим</button>
          </div>
        )}
        {!job ? (
          <div className="empty">
            <h2>Создайте первую вакансию</h2>
            <p>
              Укажите должность и требования, по которым хотите проверять
              резюме.
            </p>
          </div>
        ) : page === 1 ? (
          <div className="panel">{data.jobs.map(jobRow)}</div>
        ) : page === 2 ? (
          <div className="panel analytics">
            <h2>Отклики по этапам · {profiles.length}</h2>
            {stages.map((s) => {
              const n = profiles.filter((p) => p.stage === s).length;
              return (
                <div className="stat" key={s}>
                  <span>{s}</span>
                  <progress max={profiles.length || 1} value={n} />
                  <b>{n}</b>
                </div>
              );
            })}
            <h2>Требования в резюме</h2>
            <p>
              Доля откликов с прямым или смысловым совпадением по каждому
              требованию.
            </p>
            {job.requirements.map((t, i) => {
              const n = profiles.filter((p) =>
                ["mention", "similar"].includes(p.result.items[i].kind),
              ).length;
              return (
                <div className="stat" key={t}>
                  <span>{t}</span>
                  <progress max={profiles.length || 1} value={n} />
                  <b>
                    {n} из {profiles.length}
                  </b>
                </div>
              );
            })}
          </div>
        ) : (
          <div className={"workspace " + (mobile && active ? "drill" : "")}>
            <aside>
              <div className="row aside-title">
                <h3>Отклики</h3>
                <span>{list.length}</span>
                <select
                  aria-label="Сортировка"
                  value={sort}
                  onChange={(e) => order(e.target.value)}
                >
                  <option value="date">Сначала новые</option>
                  <option value="score">По совпадению</option>
                  <option value="name">По имени</option>
                </select>
              </div>
              <div className="row tools">
                <div className="search row">
                  <IconSearch size={19} />
                  <input
                    aria-label="Поиск"
                    placeholder="Поиск по имени или навыку"
                    value={query}
                    onChange={(e) => search(e.target.value)}
                  />
                </div>
                <button
                  aria-pressed={showFilter}
                  aria-label="Фильтр по этапу"
                  onClick={() => {
                    toggle(!showFilter);
                    filter("");
                  }}
                >
                  <IconAdjustmentsHorizontal size={19} />
                </button>
              </div>
              {showFilter && (
                <select
                  className="filter"
                  aria-label="Фильтр этапа"
                  value={stage}
                  onChange={(e) => filter(e.target.value)}
                >
                  <option value="">Все этапы</option>
                  <option value="star">Избранное</option>
                  {stages.map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              )}
              {list.map((p) => (
                <button
                  key={p.id}
                  aria-pressed={active === p}
                  className="profile"
                  onClick={() => {
                    setSelected(p.id);
                    drill(true);
                  }}
                >
                  <Avatar p={p} />
                  <span className="grow">
                    <b>{p.name}</b>
                    <small>
                      {p.role} · {p.years}
                    </small>
                  </span>
                  <strong>{p.result.score}%</strong>
                </button>
              ))}
              {!list.length && (
                <div className="empty">
                  {profiles.length ? (
                    <>
                      <p>Ничего не найдено</p>
                      <button onClick={() => pick(job.id)}>
                        Сбросить фильтры
                      </button>
                    </>
                  ) : (
                    "Откликов пока нет"
                  )}
                </div>
              )}
            </aside>
            {active ? (
              <Details
                key={active.id}
                p={active}
                others={profiles.filter((p) => p !== active)}
                back={() => drill(false)}
                refreshStars={() => updateFavorites((v) => v + 1)}
                change={(s) =>
                  run(async () => {
                    await api("profiles/" + active.id, { stage: s }, "PATCH");
                    await refresh();
                  })
                }
              />
            ) : (
              <div className="empty">
                {profiles.length
                  ? "Измените запрос или выберите другой этап."
                  : "Загрузите резюме, чтобы начать проверку."}
              </div>
            )}
          </div>
        )}
      </main>
      <Dialog.Root
        open={!!modal}
        onOpenChange={(v) => {
          if (!v && !busy) show(undefined);
        }}
      >
        <Dialog.Portal>
          <Dialog.Overlay className="shade" />
          <Dialog.Content className="modal" aria-describedby={undefined}>
            <div className="row">
              <Dialog.Title className="grow">
                {modal && forms[modal]}
              </Dialog.Title>
              <Dialog.Close disabled={busy} aria-label="Закрыть">
                <IconX size={18} />
              </Dialog.Close>
            </div>
            <form onSubmit={submit} key={modal}>
              {auth ? (
                <>
                  <label>
                    Имя пользователя
                    <input
                      name="name"
                      required
                      maxLength={100}
                      autoComplete="username"
                    />
                  </label>
                  <label>
                    Пароль
                    <input
                      required
                      minLength={8}
                      maxLength={128}
                      type="password"
                      name="password"
                      placeholder="От 8 символов"
                      autoComplete={
                        modal === "login" ? "current-password" : "new-password"
                      }
                    />
                  </label>
                  <button
                    type="button"
                    className="plain link"
                    onClick={() =>
                      show(modal === "login" ? "register" : "login")
                    }
                  >
                    {modal === "login" ? "Создать аккаунт" : "Уже есть аккаунт"}
                  </button>
                </>
              ) : modal === "add" ? (
                <>
                  <p>
                    {job?.title}
                    {data.demo &&
                      " · Для личных данных войдите в свой аккаунт."}
                  </p>
                  <label className="file">
                    <IconUpload size={19} /> PDF, DOCX или TXT до 5 МБ
                    <input
                      type="file"
                      accept=".docx,.pdf,.txt"
                      disabled={busy}
                      onChange={(e) => {
                        const file = e.target.files?.[0];
                        if (!file) return;
                        const form = new FormData();
                        form.append("file", file);
                        run(async () => {
                          const r = await api("read", form);
                          text(r.body);
                          experience(r.years);
                        });
                      }}
                    />
                  </label>
                  <label>
                    Имя кандидата
                    <input name="name" required maxLength={100} />
                  </label>
                  <div className="twins">
                    <label>
                      Должность
                      <input
                        name="role"
                        required
                        maxLength={100}
                        defaultValue={job?.title}
                      />
                    </label>
                    <label>
                      Опыт
                      <input
                        value={years}
                        placeholder="Например, 3 года"
                        maxLength={35}
                        onChange={(e) => experience(e.target.value)}
                      />
                    </label>
                  </div>
                  <label>
                    Текст резюме
                    <textarea
                      required
                      value={body}
                      minLength={5}
                      maxLength={30000}
                      onChange={(e) => text(e.target.value)}
                      placeholder="Загрузите файл или вставьте текст"
                    />
                  </label>
                </>
              ) : (
                <>
                  <label>
                    Название вакансии
                    <input
                      name="title"
                      required
                      maxLength={100}
                      defaultValue={modal === "edit" ? job?.title : ""}
                    />
                  </label>
                  <label>
                    Требования, до 20 пунктов
                    <textarea
                      name="terms"
                      required
                      defaultValue={
                        modal === "edit" ? job?.requirements.join("\n") : ""
                      }
                      placeholder="По одному на строку или через запятую"
                    />
                  </label>
                  {modal === "edit" && (
                    <p>Совпадения по всем откликам будут пересчитаны.</p>
                  )}
                </>
              )}
              {error && <div role="alert">{error}</div>}
              <button className="primary" disabled={busy}>
                {busy
                  ? "Обработка…"
                  : auth
                    ? modal === "login"
                      ? "Войти"
                      : "Зарегистрироваться"
                    : modal === "add"
                      ? "Проверить резюме"
                      : "Сохранить"}
              </button>
            </form>
          </Dialog.Content>
        </Dialog.Portal>
      </Dialog.Root>
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
