"""
rag/vectorstore.py
──────────────────
Manages a persistent ChromaDB collection that stores document chunk embeddings.

Key responsibilities
--------------------
- Create / load a persistent ChromaDB collection.
- Index (upsert) document chunks with embeddings.
- Expose a similarity-search method returning (Document, score) pairs.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Optional

import chromadb
from langchain_core.documents import Document
from loguru import logger

from .embeddings import EmbeddingModel, get_embedding_model


COLLECTION_NAME = "persona_support_kb"


class VectorStore:
    """
    ChromaDB-backed vector store for document chunk retrieval.
    """

    def __init__(
        self,
        persist_directory: str | Path = "data/chroma_db",
        embedding_model: Optional[EmbeddingModel] = None,
    ) -> None:
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        self.embedding_model = embedding_model or get_embedding_model()

        # Initialize ChromaDB persistent client
        self._client = chromadb.PersistentClient(
            path=str(self.persist_directory),
        )

        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},   # cosine similarity
        )
        logger.info(
            "VectorStore ready. Collection '%s' has %d items.",
            COLLECTION_NAME, self._collection.count(),
        )

    # ------------------------------------------------------------------
    # Indexing
    # ------------------------------------------------------------------

    def add_documents(self, documents: list[Document]) -> int:
        """
        Embed and upsert documents into the collection.

        Parameters
        ----------
        documents : list[Document]

        Returns
        -------
        int
            Number of documents successfully upserted.
        """
        if not documents:
            logger.warning("add_documents called with empty list.")
            return 0

        texts     = [d.page_content for d in documents]
        metadatas = [d.metadata     for d in documents]
        ids       = [self._make_id(d) for d in documents]

        # Batch embedding
        embeddings = self.embedding_model.embed_texts(texts)

        # Ensure metadata values are all primitive types
        safe_metas = [self._sanitize_metadata(m) for m in metadatas]

        self._collection.upsert(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=safe_metas,
        )
        logger.info("Upserted %d chunks into ChromaDB.", len(documents))
        return len(documents)

    def clear(self) -> None:
        """Delete and recreate the collection (full reset)."""
        self._client.delete_collection(COLLECTION_NAME)
        self._collection = self._client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("Collection cleared.")

    # ------------------------------------------------------------------
    # Retrieval
    # ------------------------------------------------------------------

    def similarity_search_with_score(
        self, query: str, k: int = 3
    ) -> list[tuple[Document, float]]:
        """
        Find the *k* most relevant chunks for *query*.

        Parameters
        ----------
        query : str
        k     : int

        Returns
        -------
        list[tuple[Document, float]]
            (Document, cosine_similarity_score) pairs, best first.
            Score is in range [0, 1] (higher = more similar).
        """
        if self._collection.count() == 0:
            logger.warning("VectorStore is empty — no documents indexed yet.")
            return []

        query_embedding = self.embedding_model.embed_query(query)

        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(k, self._collection.count()),
            include=["documents", "metadatas", "distances"],
        )

        pairs: list[tuple[Document, float]] = []
        for text, meta, dist in zip(
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0],
        ):
            # ChromaDB cosine distance → similarity
            similarity = max(0.0, 1.0 - dist)
            doc = Document(page_content=text, metadata=meta)
            pairs.append((doc, round(similarity, 4)))

        return pairs

    def count(self) -> int:
        """Number of chunks stored."""
        return self._collection.count()

    # ------------------------------------------------------------------
    # Private Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _make_id(doc: Document) -> str:
        """Stable, deterministic ID from content + metadata."""
        raw = doc.page_content + str(doc.metadata)
        return hashlib.md5(raw.encode()).hexdigest()

    @staticmethod
    def _sanitize_metadata(meta: dict) -> dict:
        """ChromaDB requires metadata values to be str, int, float, or bool."""
        clean = {}
        for k, v in meta.items():
            if isinstance(v, (str, int, float, bool)):
                clean[k] = v
            else:
                clean[k] = str(v)
        return clean
