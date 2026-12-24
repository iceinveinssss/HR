"""Local sentence embeddings and per-requirement evidence retrieval."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import re
from urllib.request import urlretrieve

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / ".local" / "model"
REV = "2c4055b12046f11709e9df2c122e59ffbdc2f900"
BASE = f"https://huggingface.co/Xenova/paraphrase-multilingual-MiniLM-L12-v2/resolve/{REV}/"
FILES = {
    "onnx/model_quantized.onnx": "66fc00f5f29afcaff34092e1bdd20008ca3918265a82fb9695a551e510cc4ebc",
    "tokenizer.json": "b60b6b43406a48bf3638526314f3d232d97058bc93472ff2de930d43686fa441",
}


def install():
    MODEL.mkdir(parents=True, exist_ok=True)
    for name, digest in FILES.items():
        dest = MODEL / Path(name).name
        if dest.exists() and sha256(dest.read_bytes()).hexdigest() == digest:
            continue
        temp = dest.with_suffix(".part")
        urlretrieve(BASE + name, temp)
        if sha256(temp.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Ошибка проверки файла {name}")
        temp.replace(dest)


@lru_cache(maxsize=1)
def runtime():
    tokenizer = Tokenizer.from_file(str(MODEL / "tokenizer.json"))
    tokenizer.enable_truncation(max_length=128)
    tokenizer.enable_padding(pad_id=tokenizer.token_to_id("<pad>"), pad_token="<pad>")
    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    session = ort.InferenceSession(str(MODEL / "model_quantized.onnx"), options,
                                   providers=["CPUExecutionProvider"])
    return tokenizer, session


def embed(texts):
    tokenizer, session = runtime()
    batches = []
    for start in range(0, len(texts), 12):
        tokens = tokenizer.encode_batch(texts[start:start + 12])
        ids = np.array([t.ids for t in tokens], dtype=np.int64)
        mask = np.array([t.attention_mask for t in tokens], dtype=np.int64)
        data = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
        out = session.run(None, {p.name: data[p.name] for p in session.get_inputs()})[0]
        if out.ndim == 3:
            out = (out * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
        batches.append(out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-8))
    return np.vstack(batches)


def analyze(requirements, body):
    parts = [s.strip() for s in re.split(r"[\n;]+|(?<=[.!?])\s+", body) if len(s.strip()) > 1]
    chunks = [s[i:i+350] for s in parts for i in range(0, len(s), 350)]
    if not chunks or len(chunks) > 160:
        raise ValueError("Нужен текст резюме объёмом от 1 до 160 фрагментов.")
    vectors = embed(requirements + chunks)
    size = len(requirements)
    matrix = vectors[:size] @ vectors[size:].T
    evidence = []
    for term, row in zip(requirements, matrix):
        literal = re.compile(r"(?<![\w+#])" + re.escape(term) + r"(?![\w+#])", re.I)
        direct = [i for i, part in enumerate(chunks) if literal.search(part)]
        best = max(direct or range(len(chunks)), key=lambda idx: row[idx])
        quote = chunks[best]
        negative = re.search(r"\b(?:не|нет|без|никогда|no|not|never)\b", quote, re.I)
        kind = "mention" if direct else ("similar" if row[best] >= 0.56 else "missing")
        if negative and kind != "missing":
            kind = "check"
        evidence.append(dict(term=term, kind=kind, fragment=quote if kind != "missing" else "",
                             similarity=round(float(row[best]), 3)))
    coverage = sum(item["kind"] in ("mention", "similar") for item in evidence)
    return {"score": round(100 * coverage / size), "items": evidence}


if __name__ == "__main__":
    install()
    print(analyze(["Python", "Тестирование программ"], "Пишу на Python. Проверяю качество приложений."))
