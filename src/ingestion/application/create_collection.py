"""Use case: создать новую коллекцию."""

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import uuid4

from src.shared.domain.entities.collection import Collection
from src.shared.domain.ports.repositories.collection import CollectionRepository


@dataclass(frozen=True)
class CreateCollectionInput:
    name: str
    embedding_model: str


class CreateCollection:
    """Создаёт коллекцию. Бросает CollectionAlreadyExists при конфликте имени."""

    def __init__(self, repo: CollectionRepository) -> None:
        self._repo = repo

    async def execute(self, data: CreateCollectionInput) -> Collection:
        # Шаг 1: формируем сущность (id и timestamp — на стороне приложения)
        collection = Collection(
            id=uuid4(),
            name=data.name,
            embedding_model=data.embedding_model,
            created_at=datetime.now(UTC),
        )
        # Шаг 2: сохраняем; репозиторий сам бросит CollectionAlreadyExists при конфликте
        return await self._repo.create(collection)
