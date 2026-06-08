"""SQLAlchemy-реализация DocumentContentRepository."""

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

    async def save(self, content: DocumentContent) -> None:
        """Upsert по document_id. Перезаписывает только переданные поля."""
        # Шаг 1: формируем set-словарь только из непустых полей
        values: dict[str, object] = {"document_id": content.document_id}
        if content.markdown is not None:
            values["markdown"] = content.markdown
        if content.raw_bytes is not None:
            values["raw_bytes"] = content.raw_bytes

        # Шаг 2: ON CONFLICT DO UPDATE по PK, апдейтим только переданные поля
        stmt = pg_insert(DocumentContentModel).values(**values)
        update_set = {k: stmt.excluded[k] for k in values if k != "document_id"}
        if update_set:
            stmt = stmt.on_conflict_do_update(
                index_elements=[DocumentContentModel.document_id],
                set_=update_set,
            )
        else:
            stmt = stmt.on_conflict_do_nothing()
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
