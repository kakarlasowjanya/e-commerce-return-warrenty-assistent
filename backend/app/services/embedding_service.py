from functools import lru_cache

from backend.app.config import settings


class EmbeddingServiceError(RuntimeError):
    """Raised when the configured sentence-transformer model is unavailable."""


@lru_cache(maxsize=1)
def _load_embedding_model(model_name: str):
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        raise EmbeddingServiceError(
            "Sentence Transformers is not installed. Install backend requirements first."
        ) from exc
    return SentenceTransformer(model_name)


def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []

    try:
        model = _load_embedding_model("sentence-transformers/all-MiniLM-L6-v2")
        vectors = model.encode(texts, normalize_embeddings=True)
    except OSError as exc:
        raise EmbeddingServiceError(
            "The embedding model could not be loaded. Check your internet connection "
            "and try again."
        ) from exc
    return vectors.tolist()
