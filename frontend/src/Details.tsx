import { useState, useEffect, useRef } from "react";
import {
  IconArrowLeft,
  IconArrowUpRight,
  IconCheck,
  IconEqualNot,
  IconHelpCircle,
  IconMinus,
  IconSparkles,
  IconColumns2,
  IconStar,
  IconStarFilled,
} from "@tabler/icons-react";
import { type Profile, type Item, labels, stages, date } from "./api";

export function Avatar({ p }: { p: Profile }) {
  return (
    <span aria-hidden className={"avatar tint" + (p.id % 6)}>
      {p.name
        .split(/\s+/)
        .slice(0, 2)
        .map((s) => s[0])
        .join("")}
    </span>
  );
}

function Highlight({ text, term }: { text: string; term: string }) {
  const normalize = (s: string) =>
    s.toLowerCase().replaceAll("ё", "е").replace(/1c/g, "1с");
  const i = term ? normalize(text).indexOf(normalize(term)) : -1;
  return i < 0 ? (
    <>{text}</>
  ) : (
    <>
      {text.slice(0, i)}
      <mark>{text.slice(i, i + term.length)}</mark>
      {text.slice(i + term.length)}
    </>
  );
}

function Label({ item }: { item: Item }) {
  const Icon =
    {
      mention: IconCheck,
      similar: IconSparkles,
      missing: IconMinus,
      check: IconHelpCircle,
    }[item.kind] || IconEqualNot;
  return (
    <span className={"row kind " + item.kind}>
      <Icon size={17} />
      {labels[item.kind]}
    </span>
  );
}

export function Details({
  p,
  others,
  back,
  change,
  refreshStars,
}: {
  p: Profile;
  others: Profile[];
  back: () => void;
  change: (value: string) => void;
  refreshStars: () => void;
}) {
  const [tab, setTab] = useState(0),
    [quote, setQuote] = useState(""),
    [other, setOther] = useState(0);
  const peer = others.find((x) => x.id === other) ?? others[0];
  const article = useRef<HTMLElement>(null);
  const key = "forma-favorite-" + p.id;
  const [favorite, star] = useState(localStorage.getItem(key) === "1");
  useEffect(() => {
    if (quote)
      article.current
        ?.querySelector(".source mark")
        ?.scrollIntoView({ block: "center" });
    else article.current?.scrollTo(0, 0);
  }, [tab, quote]);
  const { items, score } = p.result;
  const matched = items.filter((x) =>
    ["mention", "similar"].includes(x.kind),
  ).length;
  return (
    <article className="detail" ref={article}>
      <button className="back plain" onClick={back}>
        <IconArrowLeft />К откликам
      </button>
      <div className="row identity">
        <Avatar p={p} />
        <div className="grow">
          <h2>{p.name}</h2>
          <p>
            {p.role} · {p.years}
          </p>
        </div>
        <button
          aria-pressed={favorite}
          aria-label="В избранное"
          title="В избранное на этом устройстве"
          onClick={() => {
            localStorage.setItem(key, favorite ? "0" : "1");
            star(!favorite);
            refreshStars();
          }}
        >
          {favorite ? (
            <IconStarFilled size={18} color="#ffd595" />
          ) : (
            <IconStar size={18} />
          )}
        </button>
        <select
          aria-label="Этап подбора"
          value={p.stage}
          onChange={(e) => change(e.target.value)}
        >
          {stages.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      </div>
      <div className="row tabs">
        {["Разбор резюме", "Исходный текст", "История", "Сравнить"].map(
          (t, i) =>
            (i !== 3 || peer) && (
              <button
                key={t}
                aria-pressed={tab === i}
                className="plain"
                onClick={() => {
                  setTab(i);
                  setQuote("");
                }}
              >
                {i === 3 && <IconColumns2 size={16} />}
                {t}
              </button>
            ),
        )}
      </div>
      {tab === 0 && (
        <>
          <div className="row coverage">
            <h3 className="grow">Совпадение с требованиями</h3>
            <span>
              {matched} из {items.length}
            </span>
            <strong>{score}%</strong>
          </div>
          <div className="meter" aria-hidden>
            {items.map((item, i) => (
              <i key={item.term} className={i < matched ? "lit" : ""} />
            ))}
          </div>
          <div className="evidence">
            {items.map((item) => (
              <section key={item.term}>
                <div className="row">
                  <h4 className="grow">{item.term}</h4>
                  <Label item={item} />
                </div>
                {item.fragment ? (
                  <button
                    className="quote"
                    title="Открыть в исходном тексте"
                    onClick={() => {
                      setTab(1);
                      setQuote(item.fragment);
                    }}
                  >
                    «<Highlight text={item.fragment} term={item.term} />»
                    <span className="jump">
                      В тексте
                      <IconArrowUpRight size={15} />
                    </span>
                  </button>
                ) : (
                  <p>
                    В резюме нет явного подтверждения. Уточните у кандидата.
                  </p>
                )}
              </section>
            ))}
          </div>
          <p className="note">
            Процент отражает долю требований с прямым или смысловым совпадением.
            Проверьте цитаты до принятия решения.
          </p>
        </>
      )}
      {tab === 1 && (
        <div className="source">
          <Highlight text={p.body} term={quote} />
        </div>
      )}
      {tab === 2 &&
        [...p.history].reverse().map((h, i) => (
          <section key={i}>
            <h4>{h.stage}</h4>
            <p>
              {date(h.at)} · {new Date(h.at * 1000).toLocaleTimeString("ru-RU")}
            </p>
          </section>
        ))}
      {tab === 3 && peer && (
        <>
          <label>
            Сравнить с
            <select
              value={peer.id}
              onChange={(e) => setOther(Number(e.target.value))}
            >
              {others.map((o) => (
                <option value={o.id} key={o.id}>
                  {o.name}
                </option>
              ))}
            </select>
          </label>
          <div className="twins">
            <b>
              {p.name} · {score}%
            </b>
            <b>
              {peer.name} · {peer.result.score}%
            </b>
          </div>
          {items.map((item, i) => (
            <section key={item.term}>
              <h4>{item.term}</h4>
              <div className="twins">
                {[item, peer.result.items[i]].map((x, j) => (
                  <div key={j}>
                    <Label item={x} />
                    <p>{x.fragment || "Требует уточнения"}</p>
                  </div>
                ))}
              </div>
            </section>
          ))}
        </>
      )}
    </article>
  );
}
