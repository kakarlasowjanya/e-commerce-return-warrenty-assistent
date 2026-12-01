import sys
from types import ModuleType, SimpleNamespace

import chromadb
import pytest
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.main import app
from backend.app.schemas import AnswerResponse, PolicySource
from backend.app.services import llm_service, retrieval_service
from backend.app.services.document_processor import TextChunk
from backend.app.services.retrieval_service import retrieve_policy_chunks
from backend.app.services.vector_store import add_chunks

client = TestClient(app)


def _index_test_chunks(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "chroma_persist_directory", tmp_path / "chroma")
    add_chunks(
        document_id="electronics-doc",
        source_document="electronics-policy.pdf",
        brand_name="Example Electronics",
        chunks=[TextChunk("Returns accepted within 14 days.", page_number=2)],
        embeddings=[[1.0, 0.0]],
    )
    add_chunks(
        document_id="outfitters-doc",
        source_document="outfitters-policy.txt",
        brand_name="Example Outfitters",
        chunks=[TextChunk("Returns accepted within 30 days.", page_number=None)],
        embeddings=[[0.0, 1.0]],
    )
    monkeypatch.setattr(
        retrieval_service, "embed_texts", lambda texts: [[1.0, 0.0]]
    )


def test_retrieval_filters_documents_to_selected_brand(tmp_path, monkeypatch) -> None:
    _index_test_chunks(tmp_path, monkeypatch)

    evidence = retrieve_policy_chunks("return deadline", "Example Electronics")

    assert len(evidence) == 1
    assert evidence[0].brand_name == "Example Electronics"
    assert evidence[0].source_document == "electronics-policy.pdf"
    assert evidence[0].page_number == 2
    assert evidence[0].similarity == 1.0


def test_unknown_brand_returns_no_evidence_without_loading_model(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "chroma_persist_directory", tmp_path / "chroma")
    client = chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    client.get_or_create_collection("policy_chunks")
    monkeypatch.setattr(
        retrieval_service,
        "embed_texts",
        lambda texts: (_ for _ in ()).throw(AssertionError("model should not load")),
    )

    assert retrieve_policy_chunks("return deadline", "Unknown Brand") == []


def test_low_similarity_evidence_is_discarded(tmp_path, monkeypatch) -> None:
    _index_test_chunks(tmp_path, monkeypatch)
    monkeypatch.setattr(settings, "minimum_similarity_score", 0.75)
    monkeypatch.setattr(
        retrieval_service, "embed_texts", lambda texts: [[0.0, 1.0]]
    )

    assert (
        retrieve_policy_chunks(
            "question about unrelated topic", "Example Electronics"
        )
        == []
    )


def test_missing_api_key_is_only_required_when_evidence_exists(monkeypatch) -> None:
    from backend.app.services.llm_service import INSUFFICIENT_INFORMATION
    from backend.app.services.retrieval_service import RetrievedChunk

    monkeypatch.setattr(settings, "groq_api_key", None)
    assert (
        llm_service.generate_grounded_answer("question", "Example Brand", [])
        == INSUFFICIENT_INFORMATION
    )
    with pytest.raises(llm_service.GroqServiceError, match="GROQ_API_KEY"):
        llm_service.generate_grounded_answer(
            "question",
            "Example Brand",
            [
                RetrievedChunk(
                    text="Return window is 14 days.",
                    brand_name="Example Brand",
                    source_document="policy.txt",
                    page_number=None,
                    similarity=0.9,
                )
            ],
        )


def test_groq_prompt_contains_only_the_selected_brand_evidence(monkeypatch) -> None:
    from backend.app.services.retrieval_service import RetrievedChunk

    captured: dict[str, object] = {}

    class FakeGroq:
        def __init__(self, api_key: str) -> None:
            assert api_key == "test-key"

        @property
        def chat(self):
            return self

        @property
        def completions(self):
            return self

        def create(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                choices=[
                    SimpleNamespace(
                        message=SimpleNamespace(content="Returns are accepted for 14 days.")
                    )
                ]
            )

    fake_module = ModuleType("groq")
    fake_module.Groq = FakeGroq
    fake_module.APIError = RuntimeError
    monkeypatch.setitem(sys.modules, "groq", fake_module)
    monkeypatch.setattr(settings, "groq_api_key", "test-key")

    answer = llm_service.generate_grounded_answer(
        "How long is the return period?",
        "Example Electronics",
        [
            RetrievedChunk(
                text="Returns accepted within 14 days.",
                brand_name="Example Electronics",
                source_document="electronics.pdf",
                page_number=1,
                similarity=0.9,
            )
        ],
    )

    user_message = captured["messages"][1]["content"]
    assert "Example Electronics" in user_message
    assert "electronics.pdf, page 1" in user_message
    assert "Returns accepted within 14 days." in user_message
    assert "Example Outfitters" not in user_message
    assert answer == "Returns are accepted for 14 days."


def test_ask_endpoint_returns_grounded_answer_and_source(
    tmp_path, monkeypatch
) -> None:
    _index_test_chunks(tmp_path, monkeypatch)
    monkeypatch.setattr(
        "backend.app.services.answer_service.generate_grounded_answer",
        lambda question, brand_name, evidence: "Return window is 14 days.",
    )

    response = client.post(
        "/ask",
        json={
            "question": "What is the return window?",
            "brand_name": "Example Electronics",
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert "Example Electronics" in result["answer"]
    assert "electronics-policy.pdf, page 2" in result["answer"]
    assert result["sources"] == [
        {
            "brand_name": "Example Electronics",
            "source_document": "electronics-policy.pdf",
            "page_number": 2,
        }
    ]


def test_ask_endpoint_uses_required_fallback_when_no_relevant_evidence(
    monkeypatch,
) -> None:
    from backend.app.services.llm_service import INSUFFICIENT_INFORMATION

    monkeypatch.setattr(
        "backend.app.services.answer_service.retrieve_policy_chunks",
        lambda question, brand_name: [],
    )
    monkeypatch.setattr(
        "backend.app.services.answer_service.generate_grounded_answer",
        lambda *args: (_ for _ in ()).throw(AssertionError("Groq must not be called")),
    )

    response = client.post(
        "/ask",
        json={"question": "Can I return this?", "brand_name": "Missing Brand"},
    )

    assert response.status_code == 200
    assert response.json()["answer"] == INSUFFICIENT_INFORMATION
    assert response.json()["sources"] == []


def test_fallback_stays_exact_when_retrieval_found_citations(monkeypatch) -> None:
    from backend.app.services.answer_service import answer_policy_question
    from backend.app.services.llm_service import INSUFFICIENT_INFORMATION
    from backend.app.services.retrieval_service import RetrievedChunk

    monkeypatch.setattr(
        "backend.app.services.answer_service.retrieve_policy_chunks",
        lambda question, brand_name: [
            RetrievedChunk(
                text="Policy excerpt does not answer this question.",
                brand_name=brand_name,
                source_document="example-policy.pdf",
                page_number=4,
                similarity=0.9,
            )
        ],
    )
    monkeypatch.setattr(
        "backend.app.services.answer_service.generate_grounded_answer",
        lambda question, brand_name, evidence: INSUFFICIENT_INFORMATION,
    )

    result = answer_policy_question("unanswered question", "Example Brand")

    assert result.answer == INSUFFICIENT_INFORMATION
    assert result.sources[0].source_document == "example-policy.pdf"
    assert result.sources[0].page_number == 4


def test_compare_endpoint_keeps_brand_answers_separate(monkeypatch) -> None:
    calls: list[str] = []

    def fake_answer(question: str, brand_name: str) -> AnswerResponse:
        calls.append(brand_name)
        return AnswerResponse(
            brand_name=brand_name,
            answer=f"{brand_name}: policy answer",
            sources=[
                PolicySource(
                    brand_name=brand_name,
                    source_document=f"{brand_name}.txt",
                )
            ],
        )

    monkeypatch.setattr(
        "backend.app.services.answer_service.answer_policy_question", fake_answer
    )

    response = client.post(
        "/compare",
        json={
            "question": "Compare return windows",
            "brand_names": ["Brand A", "Brand B"],
        },
    )

    assert response.status_code == 200
    assert calls == ["Brand A", "Brand B"]
    comparisons = response.json()["comparisons"]
    assert [item["brand_name"] for item in comparisons] == ["Brand A", "Brand B"]
    assert comparisons[0]["sources"][0]["brand_name"] == "Brand A"
    assert comparisons[1]["sources"][0]["brand_name"] == "Brand B"


def test_rejects_duplicate_comparison_brands() -> None:
    response = client.post(
        "/compare",
        json={"question": "Compare policies", "brand_names": ["Brand A", "brand a"]},
    )

    assert response.status_code == 422
