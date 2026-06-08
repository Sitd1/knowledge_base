"""Доменные исключения.

Бросаются репозиториями и use case'ами на стыке с портами:
- *AlreadyExists — при конфликтах уникальности (create)
- *NotFound — когда операция требует существующую сущность (update/delete)

get_by_* методы возвращают None и НЕ бросают NotFound — это уже решение
use case'а, бросать его или нет.
"""

from typing import Any, ClassVar


class DomainError(Exception):
    """Базовое доменное исключение."""


# --- Not found ---

class EntityNotFound(DomainError):
    """Сущность не найдена."""
    entity_type: ClassVar[str] = "Entity"

    def __init__(self, identifier: Any) -> None:
        self.identifier = identifier
        super().__init__(f"{self.entity_type} not found: {identifier!r}")


class CollectionNotFound(EntityNotFound):
    entity_type = "Collection"


class DocumentNotFound(EntityNotFound):
    entity_type = "Document"


class DocumentContentNotFound(EntityNotFound):
    entity_type = "DocumentContent"


class ParentChunkNotFound(EntityNotFound):
    entity_type = "ParentChunk"


class ChildChunkNotFound(EntityNotFound):
    entity_type = "ChildChunk"


# --- Conflicts ---

class EntityAlreadyExists(DomainError):
    """Конфликт уникальности при создании."""
    entity_type: ClassVar[str] = "Entity"

    def __init__(self, identifier: Any) -> None:
        self.identifier = identifier
        super().__init__(f"{self.entity_type} already exists: {identifier!r}")


class CollectionAlreadyExists(EntityAlreadyExists):
    """Коллекция с таким name уже существует."""
    entity_type = "Collection"


class DocumentAlreadyExists(EntityAlreadyExists):
    """Документ с таким content_hash уже существует в коллекции."""
    entity_type = "Document"
