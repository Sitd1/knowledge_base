from __future__ import annotations

from datetime import datetime
from typing import Optional, Any

from sqlalchemy import (
    DateTime, ForeignKey,
    Index, Integer, Text, func, )
from sqlalchemy.orm import Mapped, mapped_column, relationship

try:
    from sqlalchemy_utils import TSVectorType
except ImportError:
    from sqlalchemy.types import UserDefinedType

    class TSVectorType(UserDefinedType):
        cache_ok = True

        def get_col_spec(self):
            return "TSVECTOR"

from src.shared.infrastructure.database.models.base import Base


class ChildChunk(Base):
    """
    Маленький кусок текста (300-500 токенов) — единица поиска.

    Поля для индексации:
        context  — 2-3 предложения от LLM о месте чанка в разделе/документе
        text_tsv — tsvector от (context + text), GIN индекс для BM25

    index_text (не хранится) = context + "\\n\\n" + text
    Именно index_text идёт в эмбеддинг и в text_tsv.

    Исключение: если ParentChunk.token_count < 150,
    создаётся один ChildChunk = сам parent (1:1), context не генерируется.
    """

    __tablename__ = "child_chunks"

    # Связи
    parent_chunk_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("parent_chunks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    doc_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("document.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )  # денормализация — чтобы не делать JOIN через parent при фильтрации

    # Контент
    text: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Позиция
    position_in_parent: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Контекстуализация (Anthropic Contextual Retrieval)
    # Промпт: document_summary + parent.section_title + parent.text [cache] + child.text
    context: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )  # 2-3 предложения от LLM

    # BM25 — строится от (context + "\n\n" + text)
    # Обновляется триггером Postgres (trg_child_chunk_tsv) при INSERT/UPDATE text или context
    text_tsv: Mapped[Optional[Any]] = mapped_column(
        TSVectorType(), nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    parent: Mapped["ParentChunk"] = relationship("ParentChunk", back_populates="children")
    document: Mapped["Document"] = relationship("Document")
    embeddings: Mapped[list["ChunkEmbedding"]] = relationship(
        "ChunkEmbedding", back_populates="child_chunk", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_child_chunks_parent_position", "parent_chunk_id", "position_in_parent"),
        Index("ix_child_chunks_doc", "doc_id"),
        Index("ix_child_chunks_tsv", "text_tsv", postgresql_using="gin"),
    )

    @property
    def index_text(self) -> str:
        """context + text для эмбеддинга (Шаг 7). Не хранится в БД."""
        if self.context:
            return self.context + "\n\n" + self.text
        return self.text

    def __repr__(self) -> str:
        return f"<ChildChunk(id={self.id}, position={self.position_in_parent})>"