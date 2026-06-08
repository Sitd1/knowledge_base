"""FastAPI dependency-провайдеры ingestion-контекста."""

from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.ingestion.application.create_collection import CreateCollection
from src.shared.infrastructure.database.async_connection.session import get_session
from src.shared.infrastructure.database.repositories.collection import (
    SqlAlchemyCollectionRepository,
)
from src.ingestion.application.register_document import RegisterDocument
from src.shared.infrastructure.database.repositories.document import (
    SqlAlchemyDocumentRepository,
)
from src.shared.infrastructure.database.repositories.document_content import (
    SqlAlchemyDocumentContentRepository,
)
SessionDep = Annotated[AsyncSession, Depends(get_session)]


def get_collection_repo(session: SessionDep) -> SqlAlchemyCollectionRepository:
    return SqlAlchemyCollectionRepository(session)


CollectionRepoDep = Annotated[SqlAlchemyCollectionRepository, Depends(get_collection_repo)]


def get_create_collection_use_case(repo: CollectionRepoDep) -> CreateCollection:
    return CreateCollection(repo)


CreateCollectionDep = Annotated[CreateCollection, Depends(get_create_collection_use_case)]

def get_document_repo(session: SessionDep) -> SqlAlchemyDocumentRepository:
    return SqlAlchemyDocumentRepository(session)


DocumentRepoDep = Annotated[SqlAlchemyDocumentRepository, Depends(get_document_repo)]


def get_document_content_repo(session: SessionDep) -> SqlAlchemyDocumentContentRepository:
    return SqlAlchemyDocumentContentRepository(session)


DocumentContentRepoDep = Annotated[
    SqlAlchemyDocumentContentRepository, Depends(get_document_content_repo)
]


def get_register_document_use_case(
    collections: CollectionRepoDep,
    documents: DocumentRepoDep,
    contents: DocumentContentRepoDep,
) -> RegisterDocument:
    return RegisterDocument(collections, documents, contents)


RegisterDocumentDep = Annotated[RegisterDocument, Depends(get_register_document_use_case)]
