# src/shared/domain/ports/repositories/embedding.py
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from shared.domain.entities.embedding import Embedding


@dataclass(frozen=True)
class SearchHit:
    """
    Результат векторного поиска.

    Возвращаем не Embedding целиком (зачем нам сам вектор после поиска?),
    а связку "id найденного child'а + score". Тексты подтянет ChildChunkRepository
    через get_by_ids в следующем шаге retrieve.
    """
    child_id: UUID
    score: float


class EmbeddingRepository(Protocol):
    """Контракт хранилища векторов и векторного поиска."""

    async def save_many(self, embeddings: list[Embedding]) -> None:
        """
        Сохранить батч эмбеддингов.

        Создаются скопом на шаге EMBEDDING после батч-вызова embedder'а.
        Семантика upsert по child_id: при переэмбеддинге (смена модели,
        ретрай) старый вектор заменяется новым.
        """
        ...

    async def search(
            self,
            query_vector: list[float],
            collection_id: UUID,
            top_k: int = 20,
    ) -> list[SearchHit]:
        """
        Top-k векторный поиск в рамках коллекции.

        Фильтр по collection_id обязателен — это граница изоляции поиска
        (разные коллекции могут жить на разных моделях, и смешивать векторы
        нельзя). На уровне БД: WHERE через join child_chunks → documents
        → collection_id, либо денормализация collection_id на embeddings
        (решим в реализации).

        Возвращает результаты в порядке убывания score.
        """
        ...

    async def delete_by_child_id(self, child_id: UUID) -> None:
        """
        Удалить вектор для одного child'а.

        Обычно срабатывает каскадом при удалении документа. Метод нужен
        для частичного переэмбеддинга (редкий сценарий).
        """
        ...
