from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class EmbeddingTypes(str, Enum):
    CHILD_TEXT = "child_text"
    PARENT_SUMMARY = "parent_summary"
    DOCUMENT_SUMMARY = "document_summary"

@dataclass
class EmbeddingEntity:
    embedding: list[float]
    model_name: str
    embedding_type: EmbeddingTypes

    child_chunk_id: int | None = None
    parent_chunk_id: int | None = None
    doc_id: int | None = None

    def validate_ids(self):
        if self.embedding_type is EmbeddingTypes.CHILD_TEXT:
            if self.child_chunk_id is None:
                raise ValueError("Child Chunk ID is required")
            if self.parent_chunk_id is None:
                raise ValueError("Parent Chunk ID is required")
            if self.doc_id is None:
                raise ValueError("Document ID is required")

        if self.embedding_type is EmbeddingTypes.PARENT_SUMMARY:
            if self.parent_chunk_id is None:
                raise ValueError("Parent Chunk ID is required")
            if self.doc_id is None:
                raise ValueError("Document ID is required")
            if self.child_chunk_id is not None:
                raise ValueError("Child Chunk ID is not required")

        if self.embedding_type is EmbeddingTypes.DOCUMENT_SUMMARY:
            if self.doc_id is None:
                raise ValueError("Document ID is required")
            if self.parent_chunk_id is not None:
                raise ValueError("Parent Chunk ID is not required")
            if self.child_chunk_id is not None:
                raise ValueError("Child Chunk ID is not required")
