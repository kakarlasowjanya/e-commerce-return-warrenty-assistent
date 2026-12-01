from fastapi import FastAPI

from backend.app.api.documents import router as documents_router
from backend.app.api.questions import router as questions_router
from backend.app.schemas import HealthResponse

app = FastAPI(
    title="E-Commerce Return & Warranty Assistant",
    description="A document-grounded assistant for return and warranty policies.",
    version="0.1.0",
)
app.include_router(documents_router)
app.include_router(questions_router)


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service="policy-assistant-api")
