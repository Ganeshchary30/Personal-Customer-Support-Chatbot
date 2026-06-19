"""
tests/test_rag.py
──────────────────
Unit tests for the RAG pipeline components.
"""

import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import MagicMock, patch
from langchain_core.documents import Document

from rag.chunker import DocumentChunker
from rag.retriever import Retriever, RetrievalResult


class TestDocumentChunker:
    """Tests for DocumentChunker."""

    def test_basic_chunking(self):
        chunker = DocumentChunker(chunk_size=100, chunk_overlap=10)
        docs = [
            Document(
                page_content="A" * 300,
                metadata={"source_document": "test.txt", "page_number_or_section": 1, "file_type": "txt"},
            )
        ]
        chunks = chunker.chunk(docs)
        assert len(chunks) > 1
        for chunk in chunks:
            assert len(chunk.page_content) <= 120  # Allow slight overflow

    def test_metadata_preserved(self):
        chunker = DocumentChunker(chunk_size=100, chunk_overlap=10)
        docs = [
            Document(
                page_content="Hello " * 50,
                metadata={"source_document": "myfile.pdf", "page_number_or_section": 3, "file_type": "pdf"},
            )
        ]
        chunks = chunker.chunk(docs)
        for chunk in chunks:
            assert chunk.metadata["source_document"] == "myfile.pdf"
            assert chunk.metadata["page_number_or_section"] == 3
            assert "chunk_index" in chunk.metadata

    def test_empty_document_list(self):
        chunker = DocumentChunker()
        chunks = chunker.chunk([])
        assert chunks == []

    def test_single_short_document(self):
        chunker = DocumentChunker(chunk_size=500, chunk_overlap=50)
        docs = [Document(page_content="Short text.", metadata={"source_document": "s.txt", "page_number_or_section": 1})]
        chunks = chunker.chunk(docs)
        assert len(chunks) == 1
        assert chunks[0].page_content == "Short text."


class TestDocumentLoader:
    """Tests for DocumentLoader using temp files."""

    def test_loads_markdown_file(self):
        from rag.document_loader import DocumentLoader
        with tempfile.TemporaryDirectory() as tmpdir:
            md_file = Path(tmpdir) / "test.md"
            md_file.write_text("# Section 1\nContent here.\n\n## Section 2\nMore content.", encoding="utf-8")
            loader = DocumentLoader(tmpdir)
            docs = loader.load_all()
            assert len(docs) >= 1
            assert any("Content here" in d.page_content for d in docs)

    def test_loads_txt_file(self):
        from rag.document_loader import DocumentLoader
        with tempfile.TemporaryDirectory() as tmpdir:
            txt_file = Path(tmpdir) / "test.txt"
            txt_file.write_text("Paragraph one.\n\nParagraph two.", encoding="utf-8")
            loader = DocumentLoader(tmpdir)
            docs = loader.load_all()
            assert len(docs) >= 1

    def test_metadata_contains_source(self):
        from rag.document_loader import DocumentLoader
        with tempfile.TemporaryDirectory() as tmpdir:
            txt_file = Path(tmpdir) / "my_document.txt"
            txt_file.write_text("Hello world content.", encoding="utf-8")
            loader = DocumentLoader(tmpdir)
            docs = loader.load_all()
            assert all("source_document" in d.metadata for d in docs)
            assert any(d.metadata["source_document"] == "my_document.txt" for d in docs)

    def test_skips_unsupported_files(self):
        from rag.document_loader import DocumentLoader
        with tempfile.TemporaryDirectory() as tmpdir:
            (Path(tmpdir) / "file.xyz").write_text("unsupported", encoding="utf-8")
            loader = DocumentLoader(tmpdir)
            docs = loader.load_all()
            assert docs == []

    def test_nonexistent_directory(self):
        from rag.document_loader import DocumentLoader
        loader = DocumentLoader("/nonexistent/path")
        docs = loader.load_all()
        assert docs == []


class TestRetriever:
    """Tests for Retriever with mocked VectorStore."""

    def _make_retriever(self, mock_results=None):
        vs = MagicMock()
        vs.count.return_value = 5 if mock_results is not None else 0
        vs.similarity_search_with_score.return_value = mock_results or []
        return Retriever(vector_store=vs, top_k=3, confidence_threshold=0.4)

    def test_retrieve_returns_result(self):
        docs = [
            (Document(page_content="relevant info", metadata={"source_document": "doc.md"}), 0.85),
        ]
        retriever = self._make_retriever(docs)
        result = retriever.retrieve("What is the policy?")
        assert result.top_score == 0.85
        assert result.is_confident is True
        assert "doc.md" in result.sources

    def test_low_confidence_detected(self):
        docs = [
            (Document(page_content="slightly relevant", metadata={"source_document": "doc.md"}), 0.25),
        ]
        retriever = self._make_retriever(docs)
        result = retriever.retrieve("obscure query")
        assert result.is_confident is False

    def test_empty_vectorstore(self):
        retriever = self._make_retriever(None)
        retriever.vector_store.count.return_value = 0
        result = retriever.retrieve("any query")
        assert result.retrieved_docs == []
        assert result.top_score == 0.0
        assert result.is_confident is False

    def test_build_context_formats_correctly(self):
        docs = [
            (Document(page_content="Policy text here", metadata={"source_document": "policy.md", "page_number_or_section": 2}), 0.75),
        ]
        retriever = self._make_retriever(docs)
        result = retriever.retrieve("policy question")
        context = retriever.build_context(result)
        assert "policy.md" in context
        assert "Policy text here" in context
        assert "0.75" in context

    def test_build_context_empty(self):
        retriever = self._make_retriever(None)
        retriever.vector_store.count.return_value = 0
        result = retriever.retrieve("query")
        context = retriever.build_context(result)
        assert "No relevant information" in context
