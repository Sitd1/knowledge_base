import logging

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert

from src.shared.domain.core.entities.embedding import EmbeddingEntity
from src.shared.infrastructure.database.models.embedding.chunk_embedding import ChunkEmbedding
from src.shared.infrastructure.database.repositories.base import BaseRepository

logger = logging.getLogger(__name__)


class ChunkEmbeddingRepository(BaseRepository[ChunkEmbedding]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ChunkEmbedding)

    async def add_embeddings_bulk(self, items: list[EmbeddingEntity]):
        """Добавить embeddings"""

        embeddings = [
            ChunkEmbedding(
                embedding=item.embedding,
                model_name=item.model_name,
                embedding_type=item.embedding_type,
                child_chunk_id=item.child_chunk_id,
                parent_chunk_id=item.parent_chunk_id,
                doc_id=item.doc_id,
            )
            for item in items
        ]


        self.session.add_all(embeddings)
        await self.session.flush()
        logger.debug("Added %d embeddings", len(embeddings))
        return embeddings


    async def bulk_upsert(self, items: list[EmbeddingEntity]) -> list[ChunkEmbedding]:
        if not items:
            return []

        values = [
            {
                "embedding": item.embedding,
                "model_name": item.model_name,
                "embedding_type": item.embedding_type,
                "child_chunk_id": item.child_chunk_id,
                "parent_chunk_id": item.parent_chunk_id,
                "doc_id": item.doc_id,
            }
            for item in items
        ]

        stmt = insert(ChunkEmbedding).values(values)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_chunk_embeddings_embedding_type_source_model",
            set_={"embedding": stmt.excluded.embedding},
        )

        await self.session.execute(stmt)
        await self.session.flush()
        logger.debug("Upserted %d embeddings", len(values))
