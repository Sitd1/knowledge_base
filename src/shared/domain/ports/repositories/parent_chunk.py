from typing import Protocol
from uuid import UUID

from src.shared.domain.entities.parent_chunk import ParentChunk


class ParentChunkRepository(Protocol):
    """Контракт хранилища parent chunks."""

    async def save_many(self, chunks: list[ParentChunk]) -> None:
        """
        Сохранить батч parent chunks одного документа.

        Батч-операция, потому что parent'ы всегда создаются скопом
        на шаге CHUNKING — нет сценария "добавить один parent к существующему документу".
        Реализация — один INSERT с executemany или COPY.
        """
        ...

    async def get_by_id(self, parent_id: UUID) -> ParentChunk | None:
        """
        Вернуть parent по id или None.

        Используется на этапе retrieve: нашли child → знаем его parent_id →
        подтягиваем parent для отдачи в LLM как контекст.
        """
        ...

    async def get_by_ids(self, parent_ids: list[UUID]) -> list[ParentChunk]:
        """
        Вернуть несколько parent'ов по списку id (без сохранения порядка).

        Основной метод для retrieve: top-k search возвращает N child'ов,
        у них M уникальных parent'ов (M ≤ N) — забираем их одним запросом
        вместо N походов в БД.
        """
        ...

    async def get_by_document_id(self, document_id: UUID) -> list[ParentChunk]:
        """
        Все parent chunks документа, отсортированные по idx.

        Используется на шаге ENRICHING (надо сгенерировать summary для каждого)
        и для context expansion при retrieve (взять соседние parent'ы к найденному).
        """
        ...

    async def set_summary(self, parent_id: UUID, summary: str) -> None:
        """
        Записать LLM-сгенерированный summary parent chunk'а.

        Заполняется на шаге ENRICHING. Отдельный точечный метод по той же
        логике, что set_summary у Document: единственное мутируемое поле.
        """
        ...
