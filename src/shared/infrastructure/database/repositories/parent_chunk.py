import logging
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.domain.core.entities.chunk import ParentChunkEntity
from src.shared.infrastructure.database.models.chunks.parent_chunk import ParentChunk
from src.shared.infrastructure.database.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class ParentChunkRepository(BaseRepository[ParentChunk]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ParentChunk)

    async def add_chunks(self, entities: List[ParentChunkEntity]) -> List[ParentChunk]:
        """Массовое добавление parent chunks."""
        chunks = [
            ParentChunk(
                doc_id=e.doc_id,
                text=e.text,
                token_count=e.token_count,
                position_in_doc=e.position_in_doc,
                start_char=e.start_char,
                end_char=e.end_char,
                section_level=e.section_level,
                section_title=e.section_title,
                headers=e.headers,
            )
            for e in entities
        ]
        self.session.add_all(chunks)
        await self.session.flush()
        logger.debug("Added %d parent chunks", len(chunks))
        return chunks

    async def get_by_document_id(self, document_id: int) -> List[ParentChunk]:
        """Получить parent chunks документа по порядку позиции."""
        stmt = (
            select(ParentChunk)
            .where(ParentChunk.doc_id == document_id)
            .order_by(ParentChunk.position_in_doc.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, parent_chunk_id: int) -> Optional[ParentChunk]:
        stmt = (
            select(ParentChunk)
            .where(ParentChunk.id == parent_chunk_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
