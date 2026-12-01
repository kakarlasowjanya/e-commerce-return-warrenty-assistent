from dataclasses import dataclass

import pymupdf


class DocumentProcessingError(ValueError):
    """Raised when a supported file cannot be converted into usable text."""


class UnsupportedDocumentTypeError(DocumentProcessingError):
    """Raised when an uploaded file does not have a supported document type."""


@dataclass(frozen=True)
class ExtractedPage:
    page_number: int | None
    text: str


@dataclass(frozen=True)
class TextChunk:
    text: str
    page_number: int | None


def extract_pages(content: bytes, suffix: str) -> list[ExtractedPage]:
    normalized_suffix = suffix.lower()
    if normalized_suffix == ".txt":
        try:
            text = content.decode("utf-8-sig").strip()
        except UnicodeDecodeError as exc:
            raise DocumentProcessingError(
                "TXT files must use UTF-8 text encoding."
            ) from exc
        if not text:
            raise DocumentProcessingError("The uploaded TXT file contains no text.")
        return [ExtractedPage(page_number=None, text=text)]

    if normalized_suffix != ".pdf":
        raise UnsupportedDocumentTypeError("Only PDF and TXT files are supported.")

    try:
        with pymupdf.open(stream=content, filetype="pdf") as document:
            pages = [
                ExtractedPage(page_number=index + 1, text=page.get_text("text").strip())
                for index, page in enumerate(document)
            ]
    except (pymupdf.FileDataError, ValueError) as exc:
        raise DocumentProcessingError(
            "The PDF could not be opened. Check that it is a valid PDF file."
        ) from exc

    pages_with_text = [page for page in pages if page.text]
    if not pages_with_text:
        raise DocumentProcessingError(
            "No selectable text was found in the PDF. Scanned-image PDFs are not supported."
        )
    return pages_with_text


def chunk_pages(
    pages: list[ExtractedPage],
    chunk_size: int,
    chunk_overlap: int,
) -> list[TextChunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be non-negative and smaller than chunk_size.")

    chunks: list[TextChunk] = []
    for page in pages:
        text = page.text.strip()
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                boundary = text.rfind(" ", start, end)
                if boundary > start + chunk_size // 2:
                    end = boundary

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    TextChunk(text=chunk_text, page_number=page.page_number)
                )
            if end >= len(text):
                break
            start = max(start + 1, end - chunk_overlap)
    return chunks
