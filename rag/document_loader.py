"""
rag/document_loader.py
──────────────────────
Loads PDF, DOCX, TXT, and Markdown documents from a directory.

Returns a list of LangChain Document objects with metadata:
  - source_document : filename
  - page_number_or_section : page index (PDFs) or section number (others)
  - file_type : "pdf" | "docx" | "txt" | "md"
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Optional

from langchain_core.documents import Document
from loguru import logger

# ─────────────────────────────────────────────────────────────────────────────
# Optional loaders — only import if library is available
# ─────────────────────────────────────────────────────────────────────────────
try:
    from pypdf import PdfReader
    _HAS_PYPDF = True
except ImportError:
    _HAS_PYPDF = False
    logger.warning("pypdf not installed — PDF loading disabled.")

try:
    from docx import Document as DocxDocument
    _HAS_DOCX = True
except ImportError:
    _HAS_DOCX = False
    logger.warning("python-docx not installed — DOCX loading disabled.")


# ─────────────────────────────────────────────────────────────────────────────
# Loader Class
# ─────────────────────────────────────────────────────────────────────────────

class DocumentLoader:
    """
    Recursively scans *docs_dir* and loads all supported files.

    Supported extensions: .pdf, .docx, .txt, .md
    """

    SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}

    def __init__(self, docs_dir: str | Path = "docs") -> None:
        self.docs_dir = Path(docs_dir)
        if not self.docs_dir.exists():
            logger.warning("Docs directory '%s' does not exist.", self.docs_dir)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def load_all(self) -> list[Document]:
        """
        Load every supported document from *docs_dir*.

        Returns
        -------
        list[Document]
            Flat list of LangChain Documents, one per page / section.
        """
        docs: list[Document] = []
        if not self.docs_dir.exists():
            logger.error("Docs directory not found: %s", self.docs_dir)
            return docs

        files = [
            f for f in self.docs_dir.rglob("*")
            if f.is_file() and f.suffix.lower() in self.SUPPORTED_EXTENSIONS
        ]

        logger.info("Found %d supported files in '%s'.", len(files), self.docs_dir)

        for file_path in files:
            try:
                loaded = self._load_file(file_path)
                docs.extend(loaded)
                logger.debug("Loaded %d chunks from '%s'.", len(loaded), file_path.name)
            except Exception as exc:
                logger.error("Failed to load '%s': %s", file_path.name, exc)

        logger.info("Total documents loaded: %d", len(docs))
        return docs

    def load_single(self, file_path: str | Path) -> list[Document]:
        """Load a single file and return its Documents."""
        return self._load_file(Path(file_path))

    # ------------------------------------------------------------------
    # Private Dispatch
    # ------------------------------------------------------------------

    def _load_file(self, path: Path) -> list[Document]:
        ext = path.suffix.lower()
        if ext == ".pdf":
            return self._load_pdf(path)
        elif ext == ".docx":
            return self._load_docx(path)
        elif ext in (".txt", ".md"):
            return self._load_text(path)
        else:
            logger.warning("Unsupported extension '%s' — skipping '%s'.", ext, path.name)
            return []

    # ------------------------------------------------------------------
    # Format-Specific Loaders
    # ------------------------------------------------------------------

    def _load_pdf(self, path: Path) -> list[Document]:
        if not _HAS_PYPDF:
            logger.error("pypdf is required to load '%s'.", path.name)
            return []
        docs: list[Document] = []
        reader = PdfReader(str(path))
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            text = text.strip()
            if not text:
                continue
            docs.append(
                Document(
                    page_content=text,
                    metadata={
                        "source_document": path.name,
                        "page_number_or_section": i + 1,
                        "file_type": "pdf",
                        "full_path": str(path),
                    },
                )
            )
        return docs

    def _load_docx(self, path: Path) -> list[Document]:
        if not _HAS_DOCX:
            logger.error("python-docx is required to load '%s'.", path.name)
            return []
        docx = DocxDocument(str(path))
        docs: list[Document] = []
        section_num = 1
        current_section: list[str] = []

        for para in docx.paragraphs:
            text = para.text.strip()
            if not text:
                continue
            # Start a new section at each Heading style
            if para.style.name.startswith("Heading"):
                if current_section:
                    docs.append(self._make_doc(
                        "\n".join(current_section), path, section_num, "docx"
                    ))
                    section_num += 1
                current_section = [text]
            else:
                current_section.append(text)

        # Flush remaining content
        if current_section:
            docs.append(self._make_doc(
                "\n".join(current_section), path, section_num, "docx"
            ))
        return docs

    def _load_text(self, path: Path) -> list[Document]:
        encoding = "utf-8"
        try:
            text = path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            text = path.read_text(encoding="latin-1")

        docs: list[Document] = []
        ext = path.suffix.lower()

        if ext == ".md":
            # Split on Markdown headings
            sections = self._split_markdown(text)
        else:
            # Split on double newlines for plain text
            sections = [s.strip() for s in text.split("\n\n") if s.strip()]

        for i, section in enumerate(sections):
            docs.append(self._make_doc(section, path, i + 1, ext.lstrip(".")))

        return docs

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _make_doc(
        content: str, path: Path, section: int, file_type: str
    ) -> Document:
        return Document(
            page_content=content,
            metadata={
                "source_document": path.name,
                "page_number_or_section": section,
                "file_type": file_type,
                "full_path": str(path),
            },
        )

    @staticmethod
    def _split_markdown(text: str) -> list[str]:
        """Split markdown on headings (# / ## / ###) while keeping heading text."""
        import re
        parts = re.split(r"(?m)^(#{1,3} .+)$", text)
        sections: list[str] = []
        buffer: list[str] = []
        for part in parts:
            if re.match(r"^#{1,3} ", part):
                if buffer:
                    sections.append("\n".join(buffer).strip())
                    buffer = []
                buffer.append(part)
            elif part.strip():
                buffer.append(part.strip())
        if buffer:
            sections.append("\n".join(buffer).strip())
        return [s for s in sections if s]
