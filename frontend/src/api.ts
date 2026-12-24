export type Job = { id: number; title: string; requirements: string[] };
export type Item = {
  term: string;
  kind: "mention" | "similar" | "missing" | "check";
  fragment: string;
  similarity: number;
};
export type Profile = {
  id: number;
  job: number;
  name: string;
  role: string;
  years: string;
  stage: string;
  body: string;
  created: number;
  history: { stage: string; at: number }[];
  result: { score: number; items: Item[] };
};
export type Workspace = {
  name: string;
  demo: boolean;
  jobs: Job[];
  profiles: Profile[];
};
export const stages = ["Новый", "На рассмотрении", "Интервью", "В резерве"];
export const labels = {
  mention: "Прямое упоминание",
  similar: "По смыслу",
  missing: "Не найдено",
  check: "Уточнить",
};
export async function api(
  path: string,
  data?: unknown,
  method = data ? "POST" : "GET",
) {
  const form = data instanceof FormData;
  const r = await fetch("/api/" + path, {
    method,
    headers: form ? {} : { "Content-Type": "application/json" },
    body: form ? data : JSON.stringify(data),
  });
  const res = await r.json();
  if (!r.ok)
    throw Error(
      typeof res.detail === "string"
        ? res.detail
        : "Проверьте длину и формат полей.",
    );
  return res;
}
export function date(t: number) {
  return new Date(t * 1000).toLocaleDateString("ru-RU", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}
