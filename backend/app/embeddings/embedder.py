
import os
from functools import lru_cache

# Force Hugging Face offline mode to prevent 20-second network polling timeouts
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

import numpy as np
from sentence_transformers import SentenceTransformer


MODEL_NAME = "BAAI/bge-small-en-v1.5"
EMBEDDING_DIMENSION = 384

# BGE recommends this instruction for short retrieval queries.
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """
    Load the embedding model once and reuse it.
    """
    return SentenceTransformer(MODEL_NAME, device="cpu")


def embed_documents(
    texts: list[str],
    batch_size: int = 32
) -> list[list[float]]:
    """
    Generate normalized embeddings for document chunks.
    """
    if not texts:
        return []

    model = get_embedding_model()

    vectors = model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )

    return vectors.tolist()


def embed_query(query: str) -> list[float]:
    """
    Generate a normalized embedding for a search query.
    """
    if not query.strip():
        raise ValueError("Query cannot be empty.")

    model = get_embedding_model()

    vector = model.encode(
        QUERY_PREFIX + query.strip(),
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False,
    )

    return vector.tolist()
