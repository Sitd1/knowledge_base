from typing import Protocol
from uuid import UUID

from src.shared.domain.entities.document import Document, DocumentStatus


class DocumentRepository(Protocol):
    """Контракт хранилища документов. Реализация — в infrastructure/."""

    async def create(self, document: Document) -> Document:
        """
        Сохранить новый документ.

        Должен бросить исключение (DocumentAlreadyExists), если в коллекции
        уже есть документ с таким content_hash — на этом строится дедупликация.
        """
        ...

    async def get_by_id(self, document_id: UUID) -> Document | None:
        """Вернуть документ по id или None, если не найден."""
        ...

    async def get_by_hash(self, collection_id: UUID, content_hash: str) -> Document | None:
        """
        Вернуть документ с таким же содержимым в коллекции или None.

        Используется на этапе загрузки: до парсинга считаем sha256 от байтов
        и проверяем, не загружен ли уже такой файл — экономим парсинг и эмбеддинги.
        """
        ...

    async def list_by_collection(
            self,
            collection_id: UUID,
            status: DocumentStatus | None = None,
    ) -> list[Document]:
        """
        Список документов коллекции, опционально с фильтром по статусу.

        Фильтр по статусу нужен для разных сценариев:
        - status=READY — для UI «доступные документы»
        - status=FAILED — для отображения ошибок и ретраев
        - status=None — всё, для админских вью

        Без пагинации на старте — добавим при необходимости.
        """
        ...

    async def update_status(
            self,
            document_id: UUID,
            status: DocumentStatus,
            error_message: str | None = None,
    ) -> None:
        """
        Обновить статус документа (и опционально error_message).

        Отдельный метод, а не общий update — статус меняется часто и атомарно
        на каждом шаге пайплайна. Явный метод делает намерение очевидным
        и позволяет добавить, например, лог переходов или event-эмиттинг.
        """
        ...

    async def set_summary(self, document_id: UUID, summary: str) -> None:
        """
        Записать LLM-сгенерированный summary документа.

        Отдельный метод по той же причине — единственное мутируемое
        бизнес-поле документа после создания.
        """
        ...

    async def delete(self, document_id: UUID) -> None:
        """
        Удалить документ.

        Каскадно удаляет content/chunks/embeddings (через ON DELETE CASCADE).
        """
        ...

    async def mark_failed(self, document_id: UUID, error: str) -> None: ...
