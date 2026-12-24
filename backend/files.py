import io
import re
from zipfile import ZipFile

import pymupdf
from docx import Document


def extract(filename: str, data: bytes) -> str:
    if len(data) > 5 * 1024**2:
        raise ValueError("Размер документа превышает 5 МБ.")
    ext = filename.lower().rsplit(".", 1)[-1]
    if ext not in ("pdf", "docx", "txt"):
        raise ValueError("Выберите PDF, DOCX или TXT.")
    try:
        if ext == "pdf":
            with pymupdf.open(stream=data, filetype="pdf") as doc:
                if doc.page_count > 15 or doc.needs_pass:
                    raise RuntimeError()
                text = "\n".join(p.get_text() for p in doc)
        elif ext == "docx":
            with ZipFile(io.BytesIO(data)) as archive:
                if sum(i.file_size for i in archive.infolist()) > 25 * 1024**2:
                    raise RuntimeError()
            doc = Document(io.BytesIO(data))
            lines = [p.text for p in doc.paragraphs]
            for table in doc.tables:
                lines += [" ".join(c.text for c in r.cells) for r in table.rows]
            text = "\n".join(lines)
        else:
            text = data.decode("utf-8-sig")
    except Exception as exc:
        raise ValueError("Не удалось прочитать файл. Проверьте формат и отсутствие пароля.") from exc
    if not text.strip():
        raise ValueError("Нет текстового слоя. Вставьте текст резюме вручную.")
    return text.replace("\x00", "").strip()


DURATION = r"\b\d{1,2}\s+(?:(?:год(?:а)?|лет)(?:\s+\d{1,2}\s+месяц(?:а|ев)?)?|месяц(?:а|ев)?)\b"


def experience(content):
    """Prefer total experience. Do not treat age or arbitrary dates as tenure."""
    for prefix in (r"(?:общий|суммарный)\s+(?:трудовой\s+)?(?:стаж|опыт)",
                   r"стаж|опыт работы|опыт"):
        match = re.search(rf"\b(?:{prefix})(?: работы)?\s*[:—–-]?\s*({DURATION})",
                          content, re.I)
        if match:
            return " ".join(match[1].split())
    match = re.match(rf"\s*({DURATION})(?=[.;,\n]|$|\s+(?:работ|вед|пиш|занима))", content, re.I)
    return match[1] if match else "Не указан"
