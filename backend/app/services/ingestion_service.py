from pathlib import Path
from uuid import uuid4

from backend.app.config import settings
from backend.app.services.document_processor import (
    DocumentProcessingError,
    UnsupportedDocumentTypeError,
    chunk_pages,
    extract_pages,
)
from backend.app.services.embedding_service import embed_texts
from backend.app.services.vector_store import add_chunks


def ingest_document(
    content: bytes,
    filename: str,
    brand_name: str,
) -> dict[str, str | int | list[int]]:
    source_document = Path(filename.replace("\\", "/")).name
    suffix = Path(source_document).suffix.lower()
    if suffix not in {".pdf", ".txt"}:
        raise UnsupportedDocumentTypeError("Only PDF and TXT files are supported.")
    if not source_document or source_document in {".pdf", ".txt"}:
        raise DocumentProcessingError("The uploaded file must have a filename.")
    if not content:
        raise DocumentProcessingError("The uploaded file is empty.")

    pages = extract_pages(content, suffix)
    chunks = chunk_pages(pages, settings.chunk_size, settings.chunk_overlap)
    document_id = str(uuid4())

    settings.upload_directory.mkdir(parents=True, exist_ok=True)
    saved_path = settings.upload_directory / f"{document_id}{suffix}"
    saved_path.write_bytes(content)

    indexed = False
    try:
        embeddings = embed_texts([chunk.text for chunk in chunks])
        add_chunks(
            document_id=document_id,
            source_document=source_document,
            brand_name=brand_name,
            chunks=chunks,
            embeddings=embeddings,
        )
        indexed = True
    finally:
        if not indexed and saved_path.exists():
            saved_path.unlink()

    page_numbers = sorted(
        {chunk.page_number for chunk in chunks if chunk.page_number is not None}
    )
    return {
        "document_id": document_id,
        "brand_name": brand_name,
        "source_document": source_document,
        "chunks_indexed": len(chunks),
        "page_numbers": page_numbers,
    }
