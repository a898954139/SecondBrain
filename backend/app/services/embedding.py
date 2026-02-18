"""Embedding service with Ollama primary and local fallback."""

import hashlib
from math import sqrt

import httpx

from app.config import settings


class EmbeddingService:
    """Generate embeddings for chunks and queries."""

    def __init__(self, model_name: str = "nomic-embed-text", dimensions: int = 128):
        self.model_name = model_name
        self.dimensions = dimensions

    async def embed_text(self, text: str) -> list[float]:
        """Try Ollama embeddings, fallback to deterministic local embedding."""
        vector = await self._embed_with_ollama(text)
        if vector:
            return vector
        return self._embed_fallback(text)

    async def _embed_with_ollama(self, text: str) -> list[float] | None:
        payload = {"model": self.model_name, "prompt": text}
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.post(
                    f"{settings.ollama_host}/api/embeddings",
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
                embedding = data.get("embedding")
                if isinstance(embedding, list) and embedding:
                    return [float(x) for x in embedding]
        except Exception:
            return None
        return None

    def _embed_fallback(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = [t for t in text.lower().split() if t]
        if not tokens:
            return vector
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:2], "big") % self.dimensions
            sign = 1.0 if digest[2] % 2 == 0 else -1.0
            vector[idx] += sign
        norm = sqrt(sum(x * x for x in vector))
        if norm == 0:
            return vector
        return [x / norm for x in vector]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity on two vectors, length-safe."""
    if not a or not b:
        return 0.0
    n = min(len(a), len(b))
    dot = sum(a[i] * b[i] for i in range(n))
    norm_a = sqrt(sum(x * x for x in a[:n]))
    norm_b = sqrt(sum(x * x for x in b[:n]))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)
