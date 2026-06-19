"""
rag/chunker.py
──────────────
Splits LangChain Documents into fixed-size chunks with overlap.

Default: 500 characters, 50-character overlap.
Preserves original metadata and adds chunk_index.
"""

from __future__ import annotations

import os
from typing import Any

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from loguru import logger


class DocumentChunker:
    """
    Wraps LangChain's RecursiveCharacterTextSplitter with sensible defaults
    and transparent metadata propagation.
    """

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
    ) -> None:
        self.chunk_size = int(os.getenv("CHUNK_SIZE", chunk_size))
        self.chunk_overlap = int(os.getenv("CHUNK_OVERLAP", chunk_overlap))

        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
            add_start_index=True,   # adds "start_index" to metadata
        )
        logger.info(
            "DocumentChunker initialised — chunk_size=%d overlap=%d",
            self.chunk_size, self.chunk_overlap,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def chunk(self, documents: list[Document]) -> list[Document]:
        """
        Split a list of Documents into smaller chunks.

        Each resulting chunk inherits the source document's metadata and gets
        an additional `chunk_index` field.

        Parameters
        ----------
        documents : list[Document]

        Returns
        -------
        list[Document]
            Chunked documents ready for embedding.
        """
        if not documents:
            logger.warning("chunk() called with an empty document list.")
            return []

        chunks: list[Document] = []
        for doc in documents:
            split_docs = self._splitter.split_documents([doc])
            for idx, chunk in enumerate(split_docs):
                # Preserve original metadata & add chunk index
                chunk.metadata["chunk_index"] = idx
                chunk.metadata["total_chunks_in_doc"] = len(split_docs)
                chunks.append(chunk)

        logger.info(
            "Chunked %d source docs → %d chunks (size=%d, overlap=%d).",
            len(documents), len(chunks), self.chunk_size, self.chunk_overlap,
        )
        return chunks

    def chunk_text(self, text: str, metadata: dict[str, Any] | None = None) -> list[Document]:
        """Convenience: chunk a raw string into Documents."""
        doc = Document(page_content=text, metadata=metadata or {})
        return self.chunk([doc])
