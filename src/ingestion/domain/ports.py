"""Порты ingestion-контекста: парсинг, чанкинг, суммаризация, контекстуализация."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ChunkedParent:
    """Родительский чанк вместе с детьми, полученный за один проход чанкера."""
    text: str
    children: list[str]


class Parser(Protocol):
    """Парсит исходный файл в markdown."""

    async def parse(self, content: bytes, filename: str) -> str: ...


class Chunker(Protocol):
    """Бьёт markdown на иерархию parent → children в одном вызове."""

    async def chunk(self, text: str) -> list[ChunkedParent]: ...


class Summarizer(Protocol):
    """Делает summary документа или родительского чанка."""

    async def summarize(self, text: str) -> str: ...


class Contextualizer(Protocol):
    """Добавляет child-чанку контекст относительно полного документа.

    Используется для contextual retrieval: возвращает короткое описание,
    помогающее понять, о чём фрагмент в контексте документа в целом.
    """

    async def contextualize(self, chunk: str, document: str) -> str: ...
