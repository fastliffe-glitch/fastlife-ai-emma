"""Extraction de texte (PDF, Word, Excel, CSV, TXT). Pas de résumé : aucun LLM branché."""
import io
from pathlib import PurePath

MAX_BYTES = 5_000_000
MAX_CHARS = 100_000


def extract(name: str, data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise ValueError("fichier trop gros")
    ext = PurePath(name).suffix.lower()
    if ext in (".txt", ".csv", ".md"):
        text = data.decode("utf-8-sig", errors="replace")
    elif ext == ".pdf":
        from pypdf import PdfReader
        text = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages)
    elif ext == ".docx":
        from docx import Document
        doc = Document(io.BytesIO(data))
        text = "\n".join([p.text for p in doc.paragraphs] +
                         [" | ".join(c.text for c in r.cells) for t in doc.tables for r in t.rows])
    elif ext == ".xlsx":
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        out, size = [], 0
        for ws in wb:
            for row in ws.iter_rows(values_only=True):
                line = " | ".join("" if v is None else str(v) for v in row)
                out.append(line)
                size += len(line)
                if size > MAX_CHARS:
                    break
            if size > MAX_CHARS:
                break
        text = "\n".join(out)
    else:
        raise ValueError("format non pris en charge")
    return text[:MAX_CHARS]
