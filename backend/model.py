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


VERSION = 2
THRESHOLD = 0.56
BOUNDARY = re.compile(r"[\n;]+|(?<=[.!?])\s+|,\s*(?=(?:но|зато|а|однако|не|без|планирую)\b)", re.I)
UNCERTAIN = re.compile(
    r"\b(?:не|нет|без|никогда|no|not|never|планиру\w*|собираюсь|хочу|намерен[а]?|"
    r"хотел[а]? бы|предстоит|в планах|буду изучать)\b", re.I)
META = re.compile(r"^(?:резюме|фио|должность|желаемая должность|возраст|"
                  r"телефон|e-?mail|(?:общий )?(?:стаж|опыт работы))\s*[:—–-]?", re.I)


def normalized(text):
    return re.sub(r"\b1c\b", "1с", text.casefold().replace("ё", "е"))


def fragments(body):
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    # Only skip a name/title pair in a structured header, never arbitrary skills.
    if (len(lines) >= 3 and re.fullmatch(r"[А-ЯЁ][а-яё-]+(?: [А-ЯЁ][а-яё-]+){1,2}", lines[0])
            and len(lines[1].split()) <= 5 and not re.search(r"[.,;:!?]", lines[1])
            and META.match(lines[2])):
        lines = lines[2:]
    parts = []
    for line in lines:
        for part in BOUNDARY.split(line):
            part = part.strip()
            prefix = META.match(part)
            if prefix and (not part[prefix.end():] or re.fullmatch(
                    r"[\d\s.,]+(?:года?|лет|месяц(?:а|ев)?)[.\s]*", part[prefix.end():], re.I)
                    or re.match(r"(?:фио|должность|желаемая|телефон|возраст|e-?mail)\b", part, re.I)):
                continue
            if len(part) > 1:
                parts.extend(part[i:i+350] for i in range(0, len(part), 350))
    if len(parts) > 160:
        raise ValueError("Нужен текст резюме объёмом от 1 до 160 фрагментов.")
    return parts


def analyze(requirements, body):
    chunks = fragments(body)
    if not chunks or not requirements:
        raise ValueError("Добавьте описание опыта и требования вакансии.")
    vectors = embed(requirements + chunks)
    size = len(requirements)
    matrix = vectors[:size] @ vectors[size:].T
    texts = [normalized(part) for part in chunks]
    uncertain = [bool(UNCERTAIN.search(re.sub(
        r"\b(?:без ошибок|без задержек|не только|не менее)\b", "", text))) for text in texts]
    evidence = []
    for term, row in zip(requirements, matrix):
        literal = re.compile(r"(?<![\w+#])" + re.escape(normalized(term)) + r"(?![\w+#])")
        direct = [i for i, part in enumerate(texts) if literal.search(part)]
        positive = [i for i in direct if not uncertain[i]]
        best = max(positive or direct or range(len(chunks)), key=lambda idx: row[idx])
        # Require explicit spelling for short tool names, e.g. Java vs JavaScript.
        tool = re.fullmatch(r"[a-z0-9+#.с-]+", normalized(term))
        kind = "mention" if direct else "missing"
        if not direct and not tool and row[best] >= THRESHOLD:
            kind = "similar"
        if uncertain[best] and kind != "missing":
            kind = "check"
        evidence.append(dict(term=term, kind=kind, fragment=chunks[best] if kind != "missing" else "",
                             similarity=round(float(row[best]), 3)))
    coverage = sum(item["kind"] in ("mention", "similar") for item in evidence)
    return {"score": round(100 * coverage / size), "items": evidence, "version": VERSION}


if __name__ == "__main__":
    install()
    print(analyze(["Python", "Тестирование программ"], "Пишу на Python. Проверяю качество приложений."))
