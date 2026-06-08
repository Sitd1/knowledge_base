"""Порты retrieve-контекста."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class RerankResult:
    """Результат реранка: индекс в исходном списке documents и новый score."""
    index: int
    score: float


class Reranker(Protocol):
    """Переоценивает релевантность кандидатов запросу.

    Возвращает результаты, отсортированные по убыванию score.
    """

    async def rerank(self, query: str, documents: list[str]) -> list[RerankResult]: ...
