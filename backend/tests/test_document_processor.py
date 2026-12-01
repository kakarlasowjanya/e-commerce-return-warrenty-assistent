import pymupdf
import pytest

from backend.app.services.document_processor import (
    DocumentProcessingError,
    ExtractedPage,
    chunk_pages,
    extract_pages,
)


def test_extracts_utf8_txt_as_unpaginated_text() -> None:
    pages = extract_pages(b"\xef\xbb\xbfReturn period: 30 days.", ".txt")

    assert len(pages) == 1
    assert pages[0].page_number is None
    assert pages[0].text == "Return period: 30 days."


def test_extracts_pdf_text_and_one_based_page_number() -> None:
    document = pymupdf.open()
    page = document.new_page()
    page.insert_text((72, 72), "Warranty lasts twelve months.")
    pdf_content = document.tobytes()
    document.close()

    pages = extract_pages(pdf_content, ".pdf")

    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert "twelve months" in pages[0].text


def test_rejects_invalid_pdf() -> None:
    with pytest.raises(DocumentProcessingError, match="valid PDF"):
        extract_pages(b"not a PDF", ".pdf")


def test_chunks_keep_overlap_and_page_metadata() -> None:
    pages = [ExtractedPage(page_number=3, text="alpha beta gamma delta epsilon")]

    chunks = chunk_pages(pages, chunk_size=16, chunk_overlap=5)

    assert len(chunks) > 1
    assert all(chunk.page_number == 3 for chunk in chunks)
    assert chunks[0].text.endswith(chunks[1].text.split()[0])


def test_rejects_invalid_chunk_settings() -> None:
    with pytest.raises(ValueError, match="smaller than chunk_size"):
        chunk_pages([ExtractedPage(page_number=None, text="text")], 10, 10)
