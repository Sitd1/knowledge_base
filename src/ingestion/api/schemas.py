"""Pydantic-схемы ingestion API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CreateCollectionRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    embedding_model: str = Field(min_length=1, max_length=255)


class CollectionResponse(BaseModel):
    id: UUID
    name: str
    embedding_model: str
    created_at: datetime


class DocumentResponse(BaseModel):
    id: UUID
    collection_id: UUID
    filename: str
    content_hash: str
    status: str
    created_at: datetime
