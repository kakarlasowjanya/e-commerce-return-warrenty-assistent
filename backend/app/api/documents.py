from http import HTTPStatus

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from backend.app.config import settings
from backend.app.schemas import BrandsResponse, DocumentUploadResponse
from backend.app.services.document_processor import (
    DocumentProcessingError,
    UnsupportedDocumentTypeError,
)
from backend.app.services.embedding_service import EmbeddingServiceError
from backend.app.services.ingestion_service import ingest_document
from backend.app.services.vector_store import VectorStoreError, list_brands

router = APIRouter(prefix="/documents", tags=["documents"])


@router.get("/brands", response_model=BrandsResponse)
def get_document_brands() -> BrandsResponse:
    try:
        return BrandsResponse(brands=list_brands())
    except VectorStoreError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    brand_name: str = Form(..., min_length=1, max_length=100),
    file: UploadFile = File(...),
) -> DocumentUploadResponse:
    normalized_brand = brand_name.strip()
    if not normalized_brand:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Brand name cannot be blank.",
        )

    original_filename = file.filename or ""
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
            detail=f"File is too large. Maximum size is {settings.max_upload_bytes} bytes.",
        )

    try:
        result = ingest_document(
            content=content,
            filename=original_filename,
            brand_name=normalized_brand,
        )
    except UnsupportedDocumentTypeError as exc:
        raise HTTPException(
            status_code=HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
            detail=str(exc),
        ) from exc
    except DocumentProcessingError as exc:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
    except (EmbeddingServiceError, VectorStoreError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    return DocumentUploadResponse(**result)
