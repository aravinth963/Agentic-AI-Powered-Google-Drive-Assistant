"""File text extraction for Google Docs, PDFs, DOCX, XLSX, and plain text."""

from __future__ import annotations

import io
from typing import Final

from docx import Document
from openpyxl import load_workbook
from pypdf import PdfReader

MAX_EXTRACTED_CHARS: Final[int] = 60_000


class UnsupportedFileTypeError(ValueError):
    """Raised when a binary/file type cannot be extracted as readable text."""


def extract_text_from_bytes(
    data: bytes, mime_type: str, filename: str = ""
) -> str:
    """Extract readable UTF-8 text from supported document formats."""
    lower_name = filename.lower()

    if mime_type == "application/pdf" or lower_name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        pages = [page.extract_text() or "" for page in reader.pages]
        text = "\n\n".join(p.strip() for p in pages if p.strip())
        return text[:MAX_EXTRACTED_CHARS]

    if (
        mime_type
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        or lower_name.endswith(".docx")
    ):
        doc = Document(io.BytesIO(data))
        parts = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells)
                if row_text.strip():
                    parts.append(row_text)
        return "\n".join(parts)[:MAX_EXTRACTED_CHARS]

    if (
        mime_type
        == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        or lower_name.endswith(".xlsx")
    ):
        wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        lines: list[str] = []
        for sheet in wb.sheetnames:
            ws = wb[sheet]
            lines.append(f"## Sheet: {sheet}")
            for idx, row in enumerate(ws.iter_rows(values_only=True)):
                if idx > 500:
                    lines.append("... (truncated)")
                    break
                vals = ["" if v is None else str(v) for v in row]
                if any(vals):
                    lines.append(" | ".join(vals))
        return "\n".join(lines)[:MAX_EXTRACTED_CHARS]

    if (
        mime_type.startswith("text/")
        or mime_type in {"application/json", "application/csv", "application/xml"}
        or lower_name.endswith((".txt", ".md", ".csv", ".json", ".log", ".py"))
    ):
        return data.decode("utf-8", errors="replace")[:MAX_EXTRACTED_CHARS]

    raise UnsupportedFileTypeError(
        f"Text extraction is not supported for '{filename or mime_type}' ({mime_type})."
    )
