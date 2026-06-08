from typing import Protocol
from uuid import UUID

from src.shared.domain.entities.child_chunk import ChildChunk


class ChildChunkRepository(Protocol):
    """Контракт хранилища child chunks."""

    async def save_many(self, chunks: list[ChildChunk]) -> None:
        """
        Сохранить батч child chunks одного документа.

        Батч-операция: child'ы создаются скопом на шаге CHUNKING
        (обычно сотни-тысячи на документ).
        """
        ...

    async def get_by_id(self, child_id: UUID) -> ChildChunk | None:
        """Вернуть child по id или None."""
        ...

    async def get_by_ids(self, child_ids: list[UUID]) -> list[ChildChunk]:
        """
        Вернуть несколько child'ов по списку id (без сохранения порядка).

        Горячий путь retrieve: vector search возвращает top-k id'шников
        релевантных child'ов — забираем их тексты одним запросом для
        реранкера/expand-логики.
        """
        ...

    async def get_by_parent_id(self, parent_id: UUID) -> list[ChildChunk]:
        """
        Все child chunks одного parent'а, отсортированные по idx.

        Используется на шаге ENRICHING (контекстуализация child'ов в рамках
        их parent'а) и для отладки/инспекции.
        """
        ...

    async def get_by_document_id(self, document_id: UUID) -> list[ChildChunk]:
        """
        Все child chunks документа.

        Нужен на шаге EMBEDDING: собираем все child'ы документа и шлём
        батчем в embedder. Денормализованный document_id на ChildChunk
        делает этот запрос дешёвым (без join через parent_chunks).
        """
        ...

    async def set_context(self, child_id: UUID, context: str) -> None:
        """
        Записать LLM-сгенерированный контекст для child chunk'а.

        Заполняется на шаге ENRICHING. Этот context потом склеивается
        с content перед эмбеддингом.
        """
        ...
