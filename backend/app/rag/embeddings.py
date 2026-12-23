"""
Open-source embeddings with sentence-transformers.
Model: all-MiniLM-L6-v2 (384 dimensions, fast, local, no API cost).
"""

import logging
from functools import lru_cache

from config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@lru_cache
def get_model():
    from sentence_transformers import SentenceTransformer

    model_name = getattr(settings, "EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    logger.info("Loading embedding model: %s", model_name)
    return SentenceTransformer(model_name)


def embed_texts(texts: list[str]) -> list[list[float]]:
    model = get_model()
    vectors = model.encode(texts, normalize_embeddings=True)
    return [vector.tolist() for vector in vectors]


def embed_query(text: str) -> list[float]:
    return embed_texts([text])[0]