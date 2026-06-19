"""
rag/embeddings.py
─────────────────
Wraps Sentence Transformers to produce dense vector embeddings
compatible with ChromaDB and LangChain.

Default model: all-MiniLM-L6-v2 (fast, good quality, 384-dim).
"""

from __future__ import annotations

import os
import sys
from functools import lru_cache
from typing import Optional

# Disable progress bars / tqdm to prevent windows console errors under Streamlit
os.environ["TQDM_DISABLE"] = "1"
os.environ["TRANSFORMERS_NO_TQDM"] = "1"
os.environ["HF_HUB_DISABLE_SYSPROGRESS"] = "1"

# ── Safe stdout/stderr wrapping to prevent Windows flush errors ──────────────
if sys.platform == "win32":
    class SafeStream:
        def __init__(self, original):
            self._original = original

        def write(self, data):
            try:
                self._original.write(data)
            except OSError:
                pass

        def flush(self):
            try:
                self._original.flush()
            except OSError:
                pass

        def __getattr__(self, name):
            return getattr(self._original, name)

    sys.stderr = SafeStream(sys.stderr)
    sys.stdout = SafeStream(sys.stdout)

from loguru import logger
from sentence_transformers import SentenceTransformer


class EmbeddingModel:
    """
    Singleton-style wrapper around a SentenceTransformer model.

    Usage
    -----
    em = EmbeddingModel()
    vectors = em.embed_texts(["hello world", "foo bar"])
    """

    def __init__(self, model_name: Optional[str] = None) -> None:
        self.model_name = model_name or os.getenv(
            "EMBEDDING_MODEL", "all-MiniLM-L6-v2"
        )
        logger.info("Loading embedding model: %s", self.model_name)
        self._model = SentenceTransformer(self.model_name)
        logger.info(
            "Embedding model loaded. Embedding dim: %d",
            self._model.get_sentence_embedding_dimension(),
        )

    # ------------------------------------------------------------------
    # Core Methods
    # ------------------------------------------------------------------

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """
        Embed a batch of texts.

        Parameters
        ----------
        texts : list[str]

        Returns
        -------
        list[list[float]]
            One embedding vector per input text.
        """
        if not texts:
            return []
        embeddings = self._model.encode(
            texts,
            batch_size=32,
            show_progress_bar=False,
            normalize_embeddings=True,   # cosine-friendly unit vectors
            convert_to_numpy=True,
        )
        return [emb.tolist() for emb in embeddings]

    def embed_query(self, query: str) -> list[float]:
        """Embed a single query string."""
        return self.embed_texts([query])[0]

    @property
    def dimension(self) -> int:
        """Embedding dimension."""
        return self._model.get_sentence_embedding_dimension()

    # ------------------------------------------------------------------
    # LangChain-compatible Embedding Interface
    # ------------------------------------------------------------------

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """Alias required by LangChain's Embeddings interface."""
        return self.embed_texts(texts)


# ─────────────────────────────────────────────────────────────────────────────
# Module-level cached instance
# ─────────────────────────────────────────────────────────────────────────────

@lru_cache(maxsize=1)
def get_embedding_model(model_name: str = "") -> EmbeddingModel:
    """Return a cached EmbeddingModel (created once per process)."""
    return EmbeddingModel(model_name or None)
