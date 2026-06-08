from typing import Protocol
from uuid import UUID

from src.shared.domain.entities.document_content import DocumentContent


class DocumentContentRepository(Protocol):
    """Контракт хранилища сырого извлечённого текста документов."""

    async def save(self, content: DocumentContent) -> None:
        """
        Сохранить markdown-контент документа.

        Семантика upsert: если контент для этого document_id уже есть —
        перезаписать. Это нужно для идемпотентности шага PARSING:
        при ретрае воркер парсит файл заново и пишет результат поверх.
        """
        ...

    async def get(self, document_id: UUID) -> DocumentContent | None:
        """
        Вернуть контент документа или None.

        Отдельный вызов (а не поле на Document) гарантирует, что мегабайты
        текста подгружаются только когда реально нужны — на шаге CHUNKING
        или при явном запросе оригинала.
        """
        ...

    async def delete(self, document_id: UUID) -> None:
        """
        Удалить контент.

        Обычно не вызывается напрямую: при удалении Document'а сработает
        ON DELETE CASCADE. Метод нужен для сценария "освободить место,
        оставив документ" — например, после успешного chunking сырой
        markdown больше не нужен, можно вычистить.
        """
        ...