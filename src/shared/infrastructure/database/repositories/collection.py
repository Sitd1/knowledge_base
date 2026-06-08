"""SQLAlchemy-реализация порта CollectionRepository."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.domain.entities.collection import Collection
from src.shared.domain.exceptions import CollectionAlreadyExists
from src.shared.infrastructure.database.models.collection import CollectionModel


class SqlAlchemyCollectionRepository:
    """Реализация CollectionRepository поверх SQLAlchemy + Postgres."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, collection: Collection) -> Collection:
        model = self._to_model(collection)
        self._session.add(model)
        try:
            await self._session.flush()
        except IntegrityError as e:
            # Шаг: name unique нарушен — транслируем в доменное исключение
            raise CollectionAlreadyExists(collection.name) from e
        return self._to_domain(model)

    async def get_by_id(self, collection_id: UUID) -> Collection | None:
        model = await self._session.get(CollectionModel, collection_id)
        return self._to_domain(model) if model else None

    async def get_by_name(self, name: str) -> Collection | None:
        stmt = select(CollectionModel).where(CollectionModel.name == name)
        model = (await self._session.execute(stmt)).scalar_one_or_none()
        return self._to_domain(model) if model else None

    async def list(self) -> list[Collection]:
        stmt = select(CollectionModel).order_by(CollectionModel.created_at.desc())
        models = (await self._session.execute(stmt)).scalars().all()
        return [self._to_domain(m) for m in models]

    async def delete(self, collection_id: UUID) -> None:
        model = await self._session.get(CollectionModel, collection_id)
        if model is None:
            return  # Идемпотентность: удалять нечего — это не ошибка
        await self._session.delete(model)

    # --- mapping ---

    @staticmethod
    def _to_domain(model: CollectionModel) -> Collection:
        return Collection(
            id=model.id,
            name=model.name,
            embedding_model=model.embedding_model,
            created_at=model.created_at,
        )

    @staticmethod
    def _to_model(entity: Collection) -> CollectionModel:
        return CollectionModel(
            id=entity.id,
            name=entity.name,
            embedding_model=entity.embedding_model,
            created_at=entity.created_at,
        )
