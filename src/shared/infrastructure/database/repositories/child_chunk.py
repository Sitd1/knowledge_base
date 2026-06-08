import logging
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.domain.core.entities.chunk import ChildChunkEntity
from src.shared.infrastructure.database.models.chunks.child_chunk import ChildChunk
from src.shared.infrastructure.database.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class ChildChunkRepository(BaseRepository[ChildChunk]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ChildChunk)

    async def add_chunks(self, entities: List[ChildChunkEntity]) -> List[ChildChunk]:
        """Массовое добавление child chunks."""
        chunks = [
            ChildChunk(
                parent_chunk_id=e.parent_chunk_id,
                doc_id=e.doc_id,
                text=e.text,
                token_count=e.token_count,
                position_in_parent=e.position_in_parent,
            )
            for e in entities
        ]
        self.session.add_all(chunks)
        await self.session.flush()
        logger.debug("Added %d child chunks", len(chunks))
        return chunks

    async def get_by_parent_chunk_id(self, parent_chunk_id: int) -> List[ChildChunk]:
        """Получить child chunks по parent chunk id."""
        stmt = (
            select(ChildChunk)
            .where(ChildChunk.parent_chunk_id == parent_chunk_id)
            .order_by(ChildChunk.position_in_parent.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_document_id(self, document_id: int) -> List[ChildChunk]:
        """Получить все child chunks документа."""
        stmt = (
            select(ChildChunk)
            .where(ChildChunk.doc_id == document_id)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, child_chunk_id: int) -> Optional[ChildChunk]:
        """Получить конкретный ChildChunk"""
        stmt = (
            select(ChildChunk)
            .where(ChildChunk.id == child_chunk_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
