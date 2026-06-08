# src/shared/domain/ports/repositories/collection.py
from typing import Protocol
from uuid import UUID

from shared.domain.entities.collection import Collection


class CollectionRepository(Protocol):
    """Контракт хранилища коллекций. Реализация — в infrastructure/."""

    async def create(self, collection: Collection) -> Collection:
        """
        Сохранить новую коллекцию.

        Должен бросить исключение (CollectionAlreadyExists), если имя занято —
        имя коллекции уникально в рамках владельца (или глобально, если owner_id is None).
        """
        ...

    async def get_by_id(self, collection_id: UUID) -> Collection | None:
        """Вернуть коллекцию по id или None, если не найдена."""
        ...

    async def get_by_name(self, name: str, owner_id: UUID | None = None) -> Collection | None:
        """
        Вернуть коллекцию по имени (в рамках владельца) или None.

        Нужен для сценария "загрузить файл в коллекцию по имени" — пользователю
        удобнее оперировать именем, а не uuid.
        """
        ...

    async def list(self, owner_id: UUID | None = None) -> list[Collection]:
        """
        Список коллекций владельца (или все, если owner_id is None).

        Без пагинации на старте: коллекций обычно единицы-десятки, не миллионы.
        Если упрёмся — добавим limit/offset.
        """
        ...

    async def delete(self, collection_id: UUID) -> None:
        """
        Удалить коллекцию.

        Каскадно удаляет все documents/chunks/embeddings внутри (через ON DELETE CASCADE
        на уровне БД). Это деструктивная операция, авторизация — на уровне use case.
        """
        ...
