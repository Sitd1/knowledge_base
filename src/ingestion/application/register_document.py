"""Use case: зарегистрировать документ в коллекции.

Сохраняет сырые байты + создаёт Document со статусом PENDING.
Дальнейший пайплайн (parse/chunk/embed) — отдельные use case'ы.
"""

import hashlib
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID, uuid4

from src.shared.domain.entities.document import Document, DocumentStatus
from src.shared.domain.entities.document_content import DocumentContent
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
        collection = await self._collections.get_by_id(data.collection_id)
        if collection is None:
            raise CollectionNotFound(data.collection_id)

        # Шаг 2: hash от сырых байтов
        content_hash = hashlib.sha256(data.content).hexdigest()

        # Шаг 3: создаём Document; конфликт hash в коллекции → DocumentAlreadyExists из репо
        now = datetime.now(UTC)
        document = Document(
            id=uuid4(),
            collection_id=data.collection_id,
            filename=data.filename,
            content_hash=content_hash,
            status=DocumentStatus.PENDING,
            summary=None,
            created_at=now,
            updated_at=now,
        )
        document = await self._documents.create(document)

        # Шаг 4: сохраняем сырые байты в DocumentContent
        await self._contents.save(
            DocumentContent(document_id=document.id, raw_bytes=data.content)
        )

        return document
