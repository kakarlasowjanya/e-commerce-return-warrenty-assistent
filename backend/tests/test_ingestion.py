import chromadb
from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.main import app
from backend.app.services import embedding_service
from backend.app.services.document_processor import TextChunk
from backend.app.services.vector_store import add_chunks

client = TestClient(app)


def test_sentence_transformer_adapter_returns_embedding_lists(monkeypatch) -> None:
    class FakeVectors:
        def tolist(self) -> list[list[float]]:
            return [[0.25, 0.75]]

    class FakeModel:
        def encode(
            self, texts: list[str], normalize_embeddings: bool
        ) -> FakeVectors:
            assert texts == ["policy text"]
            assert normalize_embeddings is True
            return FakeVectors()

    monkeypatch.setattr(
        embedding_service, "_load_embedding_model", lambda model_name: FakeModel()
    )

    assert embedding_service.embed_texts(["policy text"]) == [[0.25, 0.75]]


def test_chroma_persists_chunks_and_brand_source_metadata(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "chroma_persist_directory", tmp_path / "chroma")

    add_chunks(
        document_id="doc-123",
        source_document="policy.pdf",
        brand_name="Example Brand",
        chunks=[TextChunk(text="Returns within 30 days.", page_number=2)],
        embeddings=[[0.1, 0.9]],
    )

    client = chromadb.PersistentClient(path=str(tmp_path / "chroma"))
    collection = client.get_collection("policy_chunks")
    stored = collection.get(
        where={"document_id": "doc-123"},
        include=["documents", "metadatas"],
    )

    assert stored["documents"] == ["Returns within 30 days."]
    assert stored["metadatas"] == [
        {
            "brand_name": "Example Brand",
            "document_id": "doc-123",
            "page_number": 2,
            "source_document": "policy.pdf",
        }
    ]


def test_txt_upload_embeds_and_indexes_source_document(tmp_path, monkeypatch) -> None:
    from backend.app.services import ingestion_service

    monkeypatch.setattr(settings, "upload_directory", tmp_path / "uploads")
    monkeypatch.setattr(settings, "chroma_persist_directory", tmp_path / "chroma")
    monkeypatch.setattr(
        ingestion_service,
        "embed_texts",
        lambda texts: [[1.0, 0.0] for _ in texts],
    )

    response = client.post(
        "/documents/upload",
        data={"brand_name": "Example Brand"},
        files={
            "file": (
                "return-policy.txt",
                b"Unused items may be returned within 30 calendar days.",
                "text/plain",
            )
        },
    )

    assert response.status_code == 201
    result = response.json()
    assert result["brand_name"] == "Example Brand"
    assert result["source_document"] == "return-policy.txt"
    assert result["chunks_indexed"] == 1
    assert result["page_numbers"] == []
    assert len(list((tmp_path / "uploads").iterdir())) == 1


def test_rejects_empty_txt_upload() -> None:
    response = client.post(
        "/documents/upload",
        data={"brand_name": "Example Brand"},
        files={"file": ("empty.txt", b"", "text/plain")},
    )

    assert response.status_code == 422
    assert "empty" in response.json()["detail"].lower()


def test_pdf_upload_returns_source_page_numbers(tmp_path, monkeypatch) -> None:
    import pymupdf

    from backend.app.services import ingestion_service

    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "Warranty lasts twelve months.")
    pdf_content = document.tobytes()
    document.close()

    monkeypatch.setattr(settings, "upload_directory", tmp_path / "uploads")
    monkeypatch.setattr(settings, "chroma_persist_directory", tmp_path / "chroma")
    monkeypatch.setattr(
        ingestion_service,
        "embed_texts",
        lambda texts: [[1.0, 0.0] for _ in texts],
    )

    response = client.post(
        "/documents/upload",
        data={"brand_name": "Example Electronics"},
        files={"file": ("warranty.pdf", pdf_content, "application/pdf")},
    )

    assert response.status_code == 201
    assert response.json()["page_numbers"] == [1]


def test_rejects_upload_over_configured_size(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "max_upload_bytes", 8)

    response = client.post(
        "/documents/upload",
        data={"brand_name": "Example Brand"},
        files={"file": ("policy.txt", b"012345678", "text/plain")},
    )

    assert response.status_code == 413
    assert "too large" in response.json()["detail"].lower()


def test_brand_list_endpoint_returns_unique_sorted_brands(
    tmp_path, monkeypatch
) -> None:
    monkeypatch.setattr(settings, "chroma_persist_directory", tmp_path / "chroma")
    add_chunks(
        document_id="brand-a-doc-1",
        source_document="policy-a.txt",
        brand_name="Zeta Brand",
        chunks=[
            TextChunk(text="First policy chunk.", page_number=None),
            TextChunk(text="Second policy chunk.", page_number=None),
        ],
        embeddings=[[1.0, 0.0], [0.9, 0.1]],
    )
    add_chunks(
        document_id="brand-b-doc",
        source_document="policy-b.txt",
        brand_name="Alpha Brand",
        chunks=[TextChunk(text="Other policy chunk.", page_number=None)],
        embeddings=[[0.0, 1.0]],
    )

    response = client.get("/documents/brands")

    assert response.status_code == 200
    assert response.json() == {"brands": ["Alpha Brand", "Zeta Brand"]}
