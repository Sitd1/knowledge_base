"""FastAPI dependency-провайдеры ingestion-контекста."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.ingestion.application.create_collection import CreateCollection
from src.shared.infrastructure.database.async_connection.session import get_session
from src.shared.infrastructure.database.repositories.collection import (
    SqlAlchemyCollectionRepository,
)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_collection_repo(session: SessionDep) -> SqlAlchemyCollectionRepository:
    return SqlAlchemyCollectionRepository(session)


CollectionRepoDep = Annotated[SqlAlchemyCollectionRepository, Depends(get_collection_repo)]


def get_create_collection_use_case(repo: CollectionRepoDep) -> CreateCollection:
    return CreateCollection(repo)


CreateCollectionDep = Annotated[CreateCollection, Depends(get_create_collection_use_case)]
