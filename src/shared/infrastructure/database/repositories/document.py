import logging
from typing import List, Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.shared.infrastructure.database.models import ChunkEmbedding
from src.shared.infrastructure.database.models.document import Document
from src.shared.infrastructure.database.repositories.base import BaseRepository
from src.shared.domain.core.entities.document import UploadedDocument, DocumentStatus

logger = logging.getLogger(__name__)


ALLOWED_STATUSES = {
    DocumentStatus.CHUNKED.value,
    DocumentStatus.COMPLETED.value,
}


class DocumentRepository(BaseRepository[Document]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Document)

    async def get_all(self) -> List[Document]:
        """Получить список всех документов."""
        stmt = (
            select(Document)
            .order_by(Document.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_by_stream(self, stream_id: int) -> List[Document]:
        """Получить список документов для конкретного стрима."""
        stmt = (
            select(Document)
            .where(Document.stream_id == stream_id)
            .order_by(Document.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_by_stage(self, stage_id: int) -> List[Document]:
        """Получить список документов для конкретной стадии."""
        stmt = (
            select(Document)
            .where(Document.stage_id == stage_id)
            .order_by(Document.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_status(self, status: str) -> List[Document]:
        """Получить все документы с указанным статусом."""
        stmt = (
            select(Document)
            .where(Document.status == status)
            .order_by(Document.id.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_content_hash(self, content_hash: str) -> Optional[Document]:
        """Найти документ по хэшу контента с загрузкой связей иерархии."""
        stmt = (
            select(Document)
            .where(Document.content_hash == content_hash)
            .options(
                selectinload(Document.stream),
                selectinload(Document.stage),
                selectinload(Document.project),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_from_entity(
            self,
            entity: UploadedDocument,
            stream_id: int,
            stage_id: Optional[int] = None,
            project_id: Optional[int] = None
    ) -> Document:
        """Создать документ из entity UploadedDocument."""
        logger.debug(f"Creating document: {entity.file_name}")

        doc = Document(
            file_name=entity.file_name,
            content_hash=entity.content_hash,
            extension=entity.extension,
            file_size=entity.file_size,
            status=entity.status.value,
            document_type=entity.document_type,
            content_markdown=entity.content_markdown,
            stream_id=stream_id,
            stage_id=stage_id,
            project_id=project_id,
            meta_info=entity.meta_info
        )
        result = await self.add(doc)
        logger.debug(f"Document created with ID: {result.id}")
        return result

    async def update_status(self, document_id: int, status: DocumentStatus) -> None:
        stmt = (
            update(Document)
            .where(Document.id == document_id)
            .values(status=status.value)
        )
        await self.session.execute(stmt)
        await self.session.flush()

    async def get_documents_without_embeddings(self) -> list[Document]:
        stmt = (
            select(Document)
            .outerjoin(ChunkEmbedding, ChunkEmbedding.doc_id == Document.id)
            .where(ChunkEmbedding.id.is_(None))
            .where(Document.status.in_(ALLOWED_STATUSES))
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
