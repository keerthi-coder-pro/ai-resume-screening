"""Extract plain text from PDFs using multiple engines (many resumes parse with only one)."""

from __future__ import annotations

import re
from pathlib import Path


def _normalize(text: str) -> str:
    s = (text or "").replace("\x00", " ")
    s = re.sub(r"[ \t\r\f]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def _extract_pypdf2(path: Path) -> str:
    try:
        import PyPDF2
    except Exception:
        return ""
    out: list[str] = []
    try:
        with path.open("rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    out.append(t)
    except Exception:
        return ""
    return "\n".join(out)


def _extract_pdfplumber(path: Path) -> str:
    try:
        import pdfplumber
    except Exception:
        return ""
    chunks: list[str] = []
    try:
        with pdfplumber.open(str(path)) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    chunks.append(t)
    except Exception:
        return ""
    return "\n".join(chunks)


def extract_text_from_pdf(file_path: str) -> str:
    path = Path(file_path)
    if not path.is_file():
        return ""

    primary = _extract_pypdf2(path)
    secondary = _extract_pdfplumber(path)
    a = _normalize(primary)
    b = _normalize(secondary)
    if len(a) >= len(b):
        return a if len(a) >= 40 else (b or a)
    return b if len(b) >= 40 else (a or b)
