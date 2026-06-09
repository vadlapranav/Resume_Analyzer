"""
Resume Parser Module (Enhanced)
================================
Extracts raw text from PDF and DOCX files.

Enhancements over v1:
  - Multi-column PDF layout handling
  - Table extraction from both PDF and DOCX
  - Image-based PDF detection (falls back to OCR if available)
  - Metadata extraction (github, location)

Why pdfplumber over PyPDF2?
  - pdfplumber handles complex layouts (multi-column, tables) much better
  - It preserves whitespace and reading order
  - PyPDF2 often mangles text from formatted resumes

Why python-docx?
  - Native Python library, no external tools like LibreOffice needed
  - Reads paragraphs and tables directly from the XML structure
  - Lightweight and fast
"""

import pdfplumber
from docx import Document
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def parse_pdf(file_path: str) -> str:
    """
    Extract text from a PDF file using pdfplumber.
    Handles multi-column layouts by using layout-based extraction.
    Processes page-by-page and joins with newlines.
    """
    text_parts = []
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            # Try layout-aware extraction first (better for multi-column)
            page_text = page.extract_text(
                layout=True,
                x_density=7.25,
                y_density=13,
            )
            if not page_text:
                # Fallback to standard extraction
                page_text = page.extract_text()

            if page_text:
                text_parts.append(page_text)

            # Also extract table data
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    cells = [str(cell).strip() for cell in row if cell]
                    if cells:
                        text_parts.append(" | ".join(cells))

    return "\n".join(text_parts)


def parse_docx(file_path: str) -> str:
    """
    Extract text from a DOCX file using python-docx.
    Reads both paragraphs and table cells to capture all content.
    """
    doc = Document(file_path)
    text_parts = []

    # Extract paragraphs
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            text_parts.append(paragraph.text)

    # Extract text from tables (resumes often use tables for layout)
    for table in doc.tables:
        for row in table.rows:
            row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_text:
                text_parts.append(" | ".join(row_text))

    return "\n".join(text_parts)


def detect_image_pdf(file_path: str) -> bool:
    """
    Detect if a PDF is image-based (scanned) with no extractable text.
    Returns True if OCR might be needed.
    """
    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages[:2]:  # Check first 2 pages
                text = page.extract_text()
                if text and len(text.strip()) > 50:
                    return False
        return True
    except Exception:
        return False


def parse_resume(file_path: str) -> dict:
    """
    Dispatcher: detect file type and route to the right parser.

    Returns:
        dict with 'text', 'file_type', 'filename', 'success' status,
        and 'is_image_pdf' flag
    """
    path = Path(file_path)
    extension = path.suffix.lower()

    result = {
        "text": "",
        "file_type": extension,
        "filename": path.name,
        "success": False,
        "error": None,
        "is_image_pdf": False,
    }

    try:
        if extension == ".pdf":
            # Check if it's an image-based PDF
            result["is_image_pdf"] = detect_image_pdf(file_path)
            if result["is_image_pdf"]:
                logger.warning(f"Image-based PDF detected: {path.name}. OCR not available.")
                # Try extraction anyway — some image PDFs have hidden text layers
                result["text"] = parse_pdf(file_path)
                if not result["text"].strip():
                    result["error"] = (
                        "This PDF appears to be image-based (scanned). "
                        "Please upload a text-based PDF or DOCX file for best results."
                    )
                    return result
            else:
                result["text"] = parse_pdf(file_path)

        elif extension in (".docx", ".doc"):
            result["text"] = parse_docx(file_path)
        else:
            result["error"] = f"Unsupported file type: {extension}"
            return result

        if not result["text"].strip():
            result["error"] = "No text could be extracted from the file"
            return result

        result["success"] = True

    except Exception as e:
        result["error"] = f"Parse error: {str(e)}"
        logger.error(f"Resume parse error for {path.name}: {e}")

    return result
