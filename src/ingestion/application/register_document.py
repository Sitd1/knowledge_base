# src/ingestion/application/register_document.py

import hashlib
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from src.shared.domain.entities.document import Document
from src.shared.domain.entities.document_content import DocumentContent  # noqa: F401  # импорт для типов
from src.shared.domain.exceptions import CollectionNotFound
from src.shared.domain.ports.repositories.collection import CollectionRepository
from src.shared.domain.ports.repositories.document import DocumentRepository
from src.shared.domain.ports.repositories.document_content import (
    DocumentContentRepository,
)


@dataclass(frozen=True)
class RegisterDocumentInput:
    collection_id: UUID
    filename: str
    content: bytes


class RegisterDocument:
    def __init__(
        self,
        collections: CollectionRepository,
        documents: DocumentRepository,
        contents: DocumentContentRepository,
    ) -> None:
        self._collections = collections
        self._documents = documents
        self._contents = contents

    async def execute(self, data: RegisterDocumentInput) -> Document:
        # Шаг 1: коллекция должна существовать
        if await self._collections.get_by_id(data.collection_id) is None:
            raise CollectionNotFound(data.collection_id)

        # Шаг 2: производные поля
        content_hash = hashlib.sha256(data.content).hexdigest()
        extension = Path(data.filename).suffix.lstrip(".").lower()

        # Шаг 3: создаём Document; id/status/created_at — через дефолты сущности.
        # Конфликт (collection_id, content_hash) → DocumentAlreadyExists из репо.
        document = Document(
            collection_id=data.collection_id,
            filename=data.filename,
            content_hash=content_hash,
            extension=extension,
            size_bytes=len(data.content),
        )
        document = await self._documents.create(document)

        # Шаг 4: сырые байты в DocumentContent
        await self._contents.save_raw_bytes(document.id, data.content)

        return document
