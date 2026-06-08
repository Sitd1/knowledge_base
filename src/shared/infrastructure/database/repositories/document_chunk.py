import logging
from typing import List, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from src.shared.infrastructure.database.models import DocumentChunk
from src.shared.infrastructure.database.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class DocumentChunkRepository(BaseRepository[DocumentChunk]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, DocumentChunk)

    async def add_chunks(self, chunks_data: List[dict]) -> None:
        """
        Массовое добавление чанков в БД.
        chunks_data: список словарей с ключами: document_id, content, chunk_index, embedding
        """
        logger.debug(f"Bulk adding {len(chunks_data)} chunks")
        chunks = [DocumentChunk(**data) for data in chunks_data]
        self.session.add_all(chunks)
        await self.session.flush()
        logger.debug("Chunks added successfully")

    async def search_similar(
            self,
            query_embedding: List[float],
            limit: int = 5,
            min_similarity: float = 0.0
    ) -> List[Tuple[DocumentChunk, float]]:
        """
        Поиск похожих чанков с использованием косинусного сходства pgvector.
        Возвращает список кортежей (чанк, similarity).
        """
        distance = DocumentChunk.embedding.cosine_distance(query_embedding)
        similarity = (1 - distance).label("similarity")

        query = (
            select(DocumentChunk, similarity)
            .options(joinedload(DocumentChunk.document))
            .where((1 - distance) >= min_similarity)
            .order_by(distance.asc())
            .limit(limit)
        )

        result = await self.session.execute(query)
        return list(result.all())
