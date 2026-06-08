# src/shared/infrastructure/database/repositories/document_content.py

from uuid import UUID

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.domain.entities.document_content import DocumentContent
from src.shared.infrastructure.database.models.document_content import (
    DocumentContentModel,
)


class SqlAlchemyDocumentContentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def save_raw_bytes(self, document_id: UUID, raw_bytes: bytes) -> None:
        stmt = pg_insert(DocumentContentModel).values(
            document_id=document_id, raw_bytes=raw_bytes,
        ).on_conflict_do_update(
            index_elements=[DocumentContentModel.document_id],
            set_={"raw_bytes": pg_insert(DocumentContentModel).excluded.raw_bytes},
        )
        await self._session.execute(stmt)

    async def save_markdown(self, document_id: UUID, markdown: str) -> None:
        stmt = pg_insert(DocumentContentModel).values(
            document_id=document_id, markdown=markdown,
        ).on_conflict_do_update(
            index_elements=[DocumentContentModel.document_id],
            set_={"markdown": pg_insert(DocumentContentModel).excluded.markdown},
        )
        await self._session.execute(stmt)

    async def get(self, document_id: UUID) -> DocumentContent | None:
        model = await self._session.get(DocumentContentModel, document_id)
        if model is None:
            return None
        return DocumentContent(
            document_id=model.document_id,
            markdown=model.markdown,
            raw_bytes=model.raw_bytes,
        )

    async def delete(self, document_id: UUID) -> None:
        model = await self._session.get(DocumentContentModel, document_id)
        if model is None:
            return
        await self._session.delete(model)
