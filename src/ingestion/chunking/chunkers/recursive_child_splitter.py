from __future__ import annotations

from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.shared.config.document_processor_config import DocumentProcessorConfig
from src.ingestion.chunking.chunkers.base import ChildTextChunk


class RecursiveChildSplitter:
    """Разбивает текст parent-чанка на мелкие child-чанки для поиска.

    Если parent содержит меньше ``min_parent_token_count`` токенов,
    возвращается один child = весь текст parent (1:1).
    """

    def __init__(self, config: DocumentProcessorConfig) -> None:
        self._min_parent_tokens = config.min_parent_token_count
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.child_chunk_size,
            chunk_overlap=config.child_chunk_overlap,
        )

    def split_parent(self, text: str) -> list[ChildTextChunk]:
        if not text or not text.strip():
            return []

        token_count = len(text.split())
        if token_count < self._min_parent_tokens:
            return [ChildTextChunk(text=text, position=0)]

        parts = self._splitter.split_text(text)
        return [
            ChildTextChunk(text=part, position=i)
            for i, part in enumerate(parts)
            if part.strip()
        ]
