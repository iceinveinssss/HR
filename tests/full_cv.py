"""Evaluate the frozen classifier on complete synthetic profiles with evidence labels."""
import json
from pathlib import Path
from backend.model import analyze, ROOT, VERSION, REV, THRESHOLD
from tests.benchmark import metrics


def evaluate():
    rows = []
    data = json.loads(Path(__file__).with_name("resumes.json").read_text(encoding="utf-8"))
    for job in data:
        for profile in job["profiles"]:
            lines = profile["lines"]
            text = "\n".join(lines)
            items = analyze(job["terms"], text)["items"]
            for item, number in zip(items, profile["labels"], strict=True):
                quote = item["fragment"]
                assert quote in text
                found = item["kind"] in ("mention", "similar")
                correct = bool(number and found and quote in lines[number-1])
                rows.append(dict(role=job["role"], name=lines[0], **item, reference_line=number,
                                 expected=int(number > 0), literal=int(item["kind"] == "mention"),
                                 hybrid=int(found), correct_quote=correct))
    result = dict(n=len(rows), version=VERSION, revision=REV, threshold=THRESHOLD,
                  literal=metrics(rows, "literal"), hybrid=metrics(rows, "hybrid"),
                  correct_quotes=sum(r["correct_quote"] for r in rows))
    print(result)
    (ROOT / "evidence/full_cv.json").write_text(
        json.dumps({**result, "rows": rows}, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    evaluate()
