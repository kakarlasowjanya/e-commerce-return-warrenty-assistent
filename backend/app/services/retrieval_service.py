from dataclasses import dataclass

from backend.app.config import settings
from backend.app.services.embedding_service import EmbeddingServiceError, embed_texts
from backend.app.services.vector_store import COLLECTION_NAME, VectorStoreError


@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    brand_name: str
    source_document: str
    page_number: int | None
    similarity: float


def retrieve_policy_chunks(question: str, brand_name: str) -> list[RetrievedChunk]:
    try:
        import chromadb
    except ImportError as exc:
        raise VectorStoreError(
            "ChromaDB is not installed. Install backend requirements first."
        ) from exc

    if not settings.chroma_persist_directory.exists():
        return []

    try:
        client = chromadb.PersistentClient(path=str(settings.chroma_persist_directory))
        collection = client.get_collection(COLLECTION_NAME)
    except chromadb.errors.InvalidCollectionException:
        return []
    except chromadb.errors.ChromaError as exc:
        raise VectorStoreError("ChromaDB could not retrieve policy documents.") from exc

    try:
        existing_brand_records = collection.get(
            where={"brand_name": brand_name},
            limit=1,
            include=["metadatas"],
        )
        if not existing_brand_records["ids"]:
            return []
    except chromadb.errors.ChromaError as exc:
        raise VectorStoreError("ChromaDB could not retrieve policy documents.") from exc

    query_embedding = embed_texts([question])
    try:
        result = collection.query(
            query_embeddings=query_embedding,
            n_results=settings.retrieval_top_k,
            where={"brand_name": brand_name},
            include=["documents", "metadatas", "distances"],
        )
    except chromadb.errors.ChromaError as exc:
        raise VectorStoreError("ChromaDB could not retrieve policy documents.") from exc

    documents = result["documents"][0] if result["documents"] else []
    metadatas = result["metadatas"][0] if result["metadatas"] else []
    distances = result["distances"][0] if result["distances"] else []
    retrieved: list[RetrievedChunk] = []
    for text, metadata, distance in zip(documents, metadatas, distances):
        similarity = 1.0 - float(distance)
        if similarity < settings.minimum_similarity_score:
            continue
        retrieved.append(
            RetrievedChunk(
                text=text,
                brand_name=str(metadata["brand_name"]),
                source_document=str(metadata["source_document"]),
                page_number=(
                    int(metadata["page_number"])
                    if metadata.get("page_number") is not None
                    else None
                ),
                similarity=similarity,
            )
        )
    return retrieved
