from fastapi import APIRouter, HTTPException, status

from backend.app.schemas import (
    AnswerResponse,
    AskRequest,
    CompareRequest,
    CompareResponse,
)
from backend.app.services.answer_service import (
    answer_policy_question,
    compare_policy_question,
)
from backend.app.services.embedding_service import EmbeddingServiceError
from backend.app.services.llm_service import GroqServiceError
from backend.app.services.vector_store import VectorStoreError

router = APIRouter(tags=["questions"])


def _service_unavailable(exc: RuntimeError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=str(exc),
    )


@router.post("/ask", response_model=AnswerResponse)
def ask_policy_question(request: AskRequest) -> AnswerResponse:
    try:
        return answer_policy_question(request.question, request.brand_name)
    except (EmbeddingServiceError, VectorStoreError, GroqServiceError) as exc:
        raise _service_unavailable(exc) from exc


@router.post("/compare", response_model=CompareResponse)
def compare_policies(request: CompareRequest) -> CompareResponse:
    try:
        comparisons = compare_policy_question(request.question, request.brand_names)
    except (EmbeddingServiceError, VectorStoreError, GroqServiceError) as exc:
        raise _service_unavailable(exc) from exc
    return CompareResponse(question=request.question, comparisons=comparisons)
