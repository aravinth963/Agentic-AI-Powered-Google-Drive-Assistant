"""Unit tests for file parsing across TXT, DOCX, XLSX, and unsupported formats."""

from __future__ import annotations

import io
import pytest
from docx import Document
from openpyxl import Workbook

from app.drive.file_parser import UnsupportedFileTypeError, extract_text_from_bytes


def test_extract_plain_text() -> None:
    text = extract_text_from_bytes(b"Hello Drive AI", "text/plain", "notes.txt")
    assert text == "Hello Drive AI"


def test_extract_docx_text_and_table() -> None:
    doc = Document()
    doc.add_paragraph("Project Proposal Overview")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Milestone"
    table.cell(0, 1).text = "Q2"
    buf = io.BytesIO()
    doc.save(buf)

    extracted = extract_text_from_bytes(
        buf.getvalue(),
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "proposal.docx",
    )
    assert "Project Proposal Overview" in extracted
    assert "Milestone | Q2" in extracted


def test_extract_xlsx_text() -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Budget"
    ws.append(["Item", "Cost"])
    ws.append(["Cloud", 1200])
    buf = io.BytesIO()
    wb.save(buf)

    extracted = extract_text_from_bytes(
        buf.getvalue(),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "budget.xlsx",
    )
    assert "Sheet: Budget" in extracted
    assert "Cloud | 1200" in extracted


def test_reject_unsupported_binary() -> None:
    with pytest.raises(UnsupportedFileTypeError):
        extract_text_from_bytes(b"\x89PNG\r\n", "image/png", "diagram.png")
