"""Run from the root with python -m tests.benchmark. Synthetic smoke test."""
from pathlib import Path
import json
from time import perf_counter
from statistics import median

from backend.model import analyze, runtime, REV


def metrics(rows, field):
    tp, fp, tn, fn = [sum(x["expected"] == a and x[field] == b for x in rows)
                      for a, b in [(1, 1), (0, 1), (0, 0), (1, 0)]]
    return dict(tp=tp, fp=fp, tn=tn, fn=fn, precision=round(tp / max(1, tp+fp), 3),
                recall=round(tp / max(1, tp+fn), 3), f1=round(2*tp / max(1, 2*tp+fp+fn), 3))


if __name__ == "__main__":
    cases = Path(__file__).with_name("cases.tsv").read_text(encoding="utf-8").splitlines()
    rows = []
    runtime()
    for line in cases:
        field, term, text, label = line.split("\t")
        start = perf_counter()
        res = analyze([term], text)["items"][0]
        rows.append(dict(field=field, term=term, text=text, expected=int(label),
                         literal=int(res["kind"] == "mention"),
                         hybrid=int(res["kind"] in ("mention", "similar")),
                         ms=round((perf_counter()-start)*1000, 2), kind=res["kind"]))
    results = dict(n=len(rows), revision=REV, literal=metrics(rows, "literal"),
                   hybrid=metrics(rows, "hybrid"), median_ms=median(x["ms"] for x in rows))
    print(results)
    out = Path("evidence")
    out.mkdir(exist_ok=True)
    (out / "metrics.json").write_text(json.dumps({**results, "rows": rows}, ensure_ascii=False,
                                                indent=2), encoding="utf-8")
