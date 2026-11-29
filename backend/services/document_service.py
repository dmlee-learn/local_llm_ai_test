"""원작 문서 처리: 텍스트/DOCX/PDF에서 본문 추출."""
from __future__ import annotations

import os


def extract_text(filename: str, content: bytes) -> str:
    """확장자별 본문 추출. DOCX/PDF는 docx/pdf 스킬의 python-docx·pdfplumber 사용."""
    ext = os.path.splitext(filename)[1].lower()
    if ext in ("", ".txt"):
        return content.decode("utf-8", errors="replace").strip()
    if ext == ".docx":
        import io

        from docx import Document
        doc = Document(io.BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs).strip()
    if ext == ".pdf":
        import io

        from pdfplumber import open_pdf
        parts: list[str] = []
        with open_pdf(io.BytesIO(content)) as pdf:
            for page in pdf.pages:
                t = page.extract_text() or ""
                parts.append(t)
        return "\n".join(parts).strip()
    raise ValueError(f"지원하지 않는 파일 형식: {ext}")
