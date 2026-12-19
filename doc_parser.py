import io
from pathlib import Path
from pypdf import PdfReader


def extract_text(file_bytes: bytes, filename: str) -> dict:
    """Extract plain text from a PDF or TXT upload."""
    ext = Path(filename).suffix.lower()

    if ext == ".txt":
        try:
            text = file_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = file_bytes.decode("latin-1", errors="replace")
        cleaned = text.strip()
        return {
            "file_type": "txt",
            "page_count": 1,
            "text": cleaned,
            "is_empty_or_scanned": len(cleaned) < 20,
            "warning": (
                "Text file appears empty or very short." if len(cleaned) < 20 else ""
            ),
        }

    if ext == ".pdf":
        reader = PdfReader(io.BytesIO(file_bytes))
        pages = []
        for idx, page in enumerate(reader.pages, start=1):
            page_text = (page.extract_text() or "").strip()
            if page_text:
                pages.append(f"[Page {idx}]\n{page_text}")

        full_text = "\n\n".join(pages).strip()
        is_scanned = len(full_text) < 20
        return {
            "file_type": "pdf",
            "page_count": len(reader.pages),
            "text": full_text,
            "is_empty_or_scanned": is_scanned,
            "warning": (
                "No embedded text found. This PDF looks like a scanned image "
                "(OCR such as AWS Textract or Tesseract would be needed for scanned pages)."
                if is_scanned
                else ""
            ),
        }

    raise ValueError(
        f"Unsupported file type: {ext or 'unknown'}. Upload a PDF or TXT file."
    )
