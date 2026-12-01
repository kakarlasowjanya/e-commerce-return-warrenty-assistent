from backend.app.config import settings
from backend.app.services.document_processor import TextChunk

COLLECTION_NAME = "policy_chunks"


class VectorStoreError(RuntimeError):
    """Raised when ChromaDB cannot store indexed policy chunks."""


def add_chunks(
    document_id: str,
    source_document: str,
    brand_name: str,
    chunks: list[TextChunk],
    embeddings: list[list[float]],
) -> None:
    if len(chunks) != len(embeddings):
        raise ValueError("Each text chunk must have exactly one embedding.")

    try:
        import chromadb
    except ImportError as exc:
        raise VectorStoreError(
            "ChromaDB is not installed. Install backend requirements first."
        ) from exc

    settings.chroma_persist_directory.mkdir(parents=True, exist_ok=True)
    try:
        client = chromadb.PersistentClient(path=str(settings.chroma_persist_directory))
        collection = client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )

        ids = [f"{document_id}:{index}" for index in range(len(chunks))]
        metadatas = []
        for chunk in chunks:
            metadata: dict[str, str | int] = {
                "document_id": document_id,
                "source_document": source_document,
                "brand_name": brand_name,
            }
            if chunk.page_number is not None:
                metadata["page_number"] = chunk.page_number
            metadatas.append(metadata)

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=[chunk.text for chunk in chunks],
            metadatas=metadatas,
        )
    except chromadb.errors.ChromaError as exc:
        raise VectorStoreError("ChromaDB could not index the uploaded policy.") from exc


def list_brands() -> list[str]:
    if not settings.chroma_persist_directory.exists():
        return []

    try:
        import chromadb
    except ImportError as exc:
        raise VectorStoreError(
            "ChromaDB is not installed. Install backend requirements first."
        ) from exc

    try:
        client = chromadb.PersistentClient(path=str(settings.chroma_persist_directory))
        collection = client.get_collection(COLLECTION_NAME)
        total = collection.count()
        brands: set[str] = set()
        batch_size = 500
        for offset in range(0, total, batch_size):
            batch = collection.get(
                limit=batch_size,
                offset=offset,
                include=["metadatas"],
            )
            for metadata in batch["metadatas"]:
                brand_name = metadata.get("brand_name")
                if isinstance(brand_name, str) and brand_name:
                    brands.add(brand_name)
        return sorted(brands, key=str.casefold)
    except chromadb.errors.InvalidCollectionException:
        return []
    except chromadb.errors.ChromaError as exc:
        raise VectorStoreError("ChromaDB could not list policy brands.") from exc
