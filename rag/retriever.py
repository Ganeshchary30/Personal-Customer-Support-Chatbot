"""
rag/retriever.py
────────────────
High-level RAG retriever that ties together the vector store and returns
structured retrieval results with confidence metadata.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional

from langchain_core.documents import Document
from loguru import logger

from .vectorstore import VectorStore


@dataclass
class RetrievalResult:
    """Structured output from a single retrieval call."""
    query: str
    retrieved_docs: list[Document]
    scores: list[float]
    sources: list[str]
    top_score: float
    avg_score: float
    is_confident: bool        # True if top_score >= threshold
    confidence_threshold: float


class Retriever:
    """
    Wraps VectorStore and adds:
    - Configurable confidence threshold
    - Structured RetrievalResult output
    - Deduplication of retrieved sources
    """

    def __init__(
        self,
        vector_store: VectorStore,
        top_k: int = 3,
        confidence_threshold: float = 0.4,
    ) -> None:
        self.vector_store = vector_store
        self.top_k = int(os.getenv("TOP_K_RESULTS", top_k))
        self.confidence_threshold = float(
            os.getenv("CONFIDENCE_THRESHOLD", confidence_threshold)
        )
        logger.info(
            "Retriever init — top_k=%d threshold=%.2f",
            self.top_k, self.confidence_threshold,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def retrieve(self, query: str) -> RetrievalResult:
        """
        Retrieve top-k relevant chunks for the given query.

        Parameters
        ----------
        query : str

        Returns
        -------
        RetrievalResult
        """
        if self.vector_store.count() == 0:
            logger.warning("Knowledge base is empty — no retrieval possible.")
            return self._empty_result(query)

        pairs = self.vector_store.similarity_search_with_score(query, k=self.top_k)

        if not pairs:
            return self._empty_result(query)

        docs   = [p[0] for p in pairs]
        scores = [p[1] for p in pairs]

        top_score = scores[0]
        avg_score = round(sum(scores) / len(scores), 4)
        sources   = self._extract_sources(docs)
        is_confident = top_score >= self.confidence_threshold

        logger.info(
            "Retrieved %d chunks. top_score=%.3f avg=%.3f confident=%s",
            len(docs), top_score, avg_score, is_confident,
        )

        return RetrievalResult(
            query=query,
            retrieved_docs=docs,
            scores=scores,
            sources=sources,
            top_score=top_score,
            avg_score=avg_score,
            is_confident=is_confident,
            confidence_threshold=self.confidence_threshold,
        )

    # ------------------------------------------------------------------
    # Private Helpers
    # ------------------------------------------------------------------

    def _empty_result(self, query: str) -> RetrievalResult:
        return RetrievalResult(
            query=query,
            retrieved_docs=[],
            scores=[],
            sources=[],
            top_score=0.0,
            avg_score=0.0,
            is_confident=False,
            confidence_threshold=self.confidence_threshold,
        )

    @staticmethod
    def _extract_sources(docs: list[Document]) -> list[str]:
        """Return unique source document names preserving order."""
        seen: set[str] = set()
        sources: list[str] = []
        for doc in docs:
            src = doc.metadata.get("source_document", "Unknown")
            if src not in seen:
                seen.add(src)
                sources.append(src)
        return sources

    def build_context(self, result: RetrievalResult) -> str:
        """
        Format retrieved documents into a single context string for the LLM.
        """
        if not result.retrieved_docs:
            return "No relevant information found in the knowledge base."

        parts: list[str] = []
        for i, (doc, score) in enumerate(
            zip(result.retrieved_docs, result.scores), start=1
        ):
            src   = doc.metadata.get("source_document", "Unknown")
            page  = doc.metadata.get("page_number_or_section", "N/A")
            parts.append(
                f"[Source {i}: {src} | Section/Page: {page} | Score: {score:.3f}]\n"
                f"{doc.page_content}"
            )

        return "\n\n---\n\n".join(parts)
