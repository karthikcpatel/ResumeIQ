"""
parser.py
---------
Extracts plain text from uploaded resume files.
Supports: PDF (via PyMuPDF), DOC/DOCX (via python-docx)
"""

import io
import fitz          # PyMuPDF
from docx import Document


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Open a PDF from raw bytes and extract all text, page by page.
    PyMuPDF handles multi-column layouts, headers/footers, and
    embedded fonts far more reliably than pdfplumber or pdfminer
    for resume-style documents.
    """
    text_parts = []

    # fitz.open() can open from a byte stream directly
    with fitz.open(stream=file_bytes, filetype="pdf") as doc:
        for page in doc:
            page_text = page.get_text("text")   # plain text mode
            if page_text.strip():
                text_parts.append(page_text)

    full_text = "\n".join(text_parts).strip()

    if not full_text:
        raise ValueError(
            "No readable text found in this PDF. "
            "It may be a scanned image — please use a text-based PDF."
        )

    return full_text


def extract_text_from_docx(file_bytes: bytes) -> str:
    """
    Open a DOCX from raw bytes and extract paragraph text.
    python-docx reads the underlying XML directly, so formatting,
    tables, and text boxes in the main body are all captured.
    """
    doc = Document(io.BytesIO(file_bytes))

    paragraphs = [
        para.text.strip()
        for para in doc.paragraphs
        if para.text.strip()
    ]

    # Also pull text from tables (skills grids, etc.)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text and cell_text not in paragraphs:
                    paragraphs.append(cell_text)

    full_text = "\n".join(paragraphs).strip()

    if not full_text:
        raise ValueError(
            "No readable text found in this DOCX file. "
            "Please check the file is not corrupted."
        )

    return full_text


def extract_text(file_bytes: bytes, filename: str) -> str:
    """
    Dispatcher: choose the right extractor based on file extension.
    Raises ValueError for unsupported types.
    """
    ext = filename.rsplit(".", 1)[-1].lower()

    if ext == "pdf":
        return extract_text_from_pdf(file_bytes)
    elif ext in ("doc", "docx"):
        return extract_text_from_docx(file_bytes)
    else:
        raise ValueError(
            f"Unsupported file type: .{ext}. "
            "Please upload a PDF, DOC, or DOCX file."
        )
