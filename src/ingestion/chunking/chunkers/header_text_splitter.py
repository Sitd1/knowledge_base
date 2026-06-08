from __future__ import annotations

from langchain_text_splitters import MarkdownHeaderTextSplitter

from src.shared.config.document_processor_config import DocumentProcessorConfig
from src.shared.domain.core.entities.chunk import SectionLevel
from src.ingestion.chunking.chunkers.base import ParentTextChunk

_SPLIT_LEVELS: list[SectionLevel] = [
    SectionLevel.H1,
    SectionLevel.H2,
    SectionLevel.H3,
]


class MarkdownHeaderChunker:
    """Нарезает markdown-текст по заголовкам через MarkdownHeaderTextSplitter.

    Каждый чанк — self-contained: заголовки вставляются обратно в ``text``
    в формате markdown, чтобы эмбеддинг содержал полный контекст секции.
    """

    def __init__(self, config: DocumentProcessorConfig) -> None:
        self._config = config
        headers_to_split_on = [
            (lvl.md_prefix.rstrip(), lvl.langchain_key)
            for lvl in _SPLIT_LEVELS
        ]
        self._splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=headers_to_split_on,
        )

    def split_text(self, text: str) -> list[ParentTextChunk]:
        if not text:
            return []

        docs = self._splitter.split_text(text)
        chunks: list[ParentTextChunk] = []

        for position, doc in enumerate(docs):
            headers = self._extract_headers(doc.metadata)
            prefix = self._build_header_prefix(headers)
            chunk_text = f"{prefix}{doc.page_content}" if prefix else doc.page_content

            if not chunk_text.strip():
                continue

            chunks.append(ParentTextChunk(
                text=chunk_text,
                position=position,
                headers=headers,
            ))

        return chunks

    @staticmethod
    def _extract_headers(metadata: dict[str, str]) -> dict[str, str]:
        """Преобразует langchain-метаданные в ``{level: title}``."""
        headers: dict[str, str] = {}
        for lc_key, title in metadata.items():
            level = SectionLevel.from_langchain_key(lc_key)
            if level is not SectionLevel.NONE:
                headers[level.value] = title
        return headers

    @staticmethod
    def _build_header_prefix(headers: dict[str, str]) -> str:
        """Собирает markdown-заголовки для вставки перед текстом чанка."""
        lines: list[str] = []
        for key in sorted(headers, key=lambda k: int(k[1:])):
            level = SectionLevel(key)
            lines.append(f"{level.md_prefix}{headers[key]}")
        if lines:
            lines.append("")
        return "\n".join(lines)
