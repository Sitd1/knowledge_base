from __future__ import annotations

from datetime import datetime
from typing import Optional

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Integer,
    DateTime, ForeignKey,
    Index, String, func, UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared.infrastructure.database.models.base import Base

EMBEDDING_DIM = 1536  # text-embedding-3-large | 1536 = small | 768 = bge-m3


class ChunkEmbedding(Base):
    """
    Эмбеддинги для поиска. Три типа записей:

        child_text       — embed(child.context + "\\n\\n" + child.text)
                           child_chunk_id заполнен, parent_chunk_id = None

        parent_summary   — embed(parent.summary)
                           parent_chunk_id заполнен, child_chunk_id = None

        document_summary — embed(document.summary)
                           doc_id заполнен, оба chunk_id = None

    Хранение отдельно от чанков позволяет:
        - перебить эмбеддинги новой моделью без пересоздания чанков
        - хранить несколько моделей параллельно (A/B тест)
    """

    __tablename__ = "chunk_embeddings"

    # Один из трёх заполнен, остальные NULL
    child_chunk_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("child_chunks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    parent_chunk_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("parent_chunks.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    doc_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("document.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    # Вектор (pgvector)
    # 1536 — размерность text-embedding-3-small / ada-002
    # Поменяйте под свою модель
    embedding: Mapped[list[float]] = mapped_column(Vector(1536), nullable=False)

    # Метаданные эмбеддинга
    model_name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # e.g. "text-embedding-3-small"
    embedding_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # child_text | parent_summary | document_summary

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    child_chunk: Mapped[Optional["ChildChunk"]] = relationship(
        "ChildChunk", back_populates="embeddings"
    )

    __table_args__ = (
        UniqueConstraint(
            "embedding_type", "child_chunk_id", "parent_chunk_id", "doc_id", "model_name",
            name="uq_chunk_embeddings_embedding_type_source_model",
        ),
        Index(
            "ix_chunk_embeddings_vector",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        Index("ix_chunk_embeddings_type", "embedding_type"),
    )

    def __repr__(self) -> str:
        return f"<ChunkEmbedding(id={self.id}, type='{self.embedding_type}', model='{self.model_name}')>"
