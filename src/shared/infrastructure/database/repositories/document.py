"""SQLAlchemy-реализация DocumentRepository."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.domain.entities.document import Document, DocumentStatus
from src.shared.domain.exceptions import DocumentAlreadyExists, DocumentNotFound
from src.shared.infrastructure.database.models.document import DocumentModel


class SqlAlchemyDocumentRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, document: Document) -> Document:
        model = self._to_model(document)
        self._session.add(model)
        try:
            await self._session.flush()
        except IntegrityError as e:
            raise DocumentAlreadyExists(
                f"collection={document.collection_id}, hash={document.content_hash}"
            ) from e
        return self._to_domain(model)

    async def get_by_id(self, document_id: UUID) -> Document | None:
        model = await self._session.get(DocumentModel, document_id)
        return self._to_domain(model) if model else None

    async def get_by_hash(
        self, collection_id: UUID, content_hash: str
    ) -> Document | None:
        stmt = select(DocumentModel).where(
            DocumentModel.collection_id == collection_id,
            DocumentModel.content_hash == content_hash,
        )
        model = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def list_by_collection(
        self, collection_id: UUID, status: DocumentStatus | None = None
    ) -> list[Document]:
        stmt = select(DocumentModel).where(DocumentModel.collection_id == collection_id)
        if status is not None:
            stmt = stmt.where(DocumentModel.status == status)
        stmt = stmt.order_by(DocumentModel.created_at.desc())
        models = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(m) for m in models]

    async def update_status(self, document_id: UUID, status: DocumentStatus) -> None:
        result = await self._session.execute(
            update(DocumentModel)
            .where(DocumentModel.id == document_id)
            .values(status=status, updated_at=datetime.now(UTC))
        )
        if result.rowcount == 0:
            raise DocumentNotFound(document_id)

    async def set_summary(self, document_id: UUID, summary: str) -> None:
        result = await self._session.execute(
            update(DocumentModel)
            .where(DocumentModel.id == document_id)
            .values(summary=summary, updated_at=datetime.now(UTC))
        )
        if result.rowcount == 0:
            raise DocumentNotFound(document_id)

    async def delete(self, document_id: UUID) -> None:
        model = await self._session.get(DocumentModel, document_id)
        if model is None:
            return  # идемпотентно
        await self._session.delete(model)

    @staticmethod
    def _to_domain(model: DocumentModel) -> Document:
        return Document(
            id=model.id,
            collection_id=model.collection_id,
            filename=model.filename,
            content_hash=model.content_hash,
            extension=model.extension,
            size_bytes=model.size_bytes,
            status=model.status,
            summary=model.summary,
            error_message=model.error_message,
            meta_info=model.meta_info,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _to_model(entity: Document) -> DocumentModel:
        return DocumentModel(
            id=entity.id,
            collection_id=entity.collection_id,
            filename=entity.filename,
            content_hash=entity.content_hash,
            extension=entity.extension,
            size_bytes=entity.size_bytes,
            status=entity.status,
            summary=entity.summary,
            error_message=entity.error_message,
            meta_info=entity.meta_info,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
