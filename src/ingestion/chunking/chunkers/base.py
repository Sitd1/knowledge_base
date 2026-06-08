from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class ParentTextChunk:
    """Результат нарезки текста — без привязки к доменной сущности.

    Для MarkdownHeaderChunker поле ``text`` включает заголовки в формате
    markdown (self-contained chunk, готовый к эмбеддингу).
    ``headers`` хранит структурированную иерархию заголовков секции.
    """

    text: str
    position: int
    start_char: int | None = None
    end_char: int | None = None
    headers: dict[str, str] = field(default_factory=dict)


class DocumentChunkerInterface(Protocol):
    def split_text(self, text: str) -> list[ParentTextChunk]: ...


@dataclass(frozen=True)
class ChildTextChunk:
    """Результат нарезки parent-чанка на мелкие фрагменты для поиска."""

    text: str
    position: int
