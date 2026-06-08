from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger, DateTime, ForeignKey,
    Index, Integer, String, Text, func, )
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.shared.domain.core.entities.chunk import SectionLevel
from src.shared.infrastructure.database.models.base import Base


class ParentChunk(Base):
    """
    Крупный раздел документа (текст под заголовком H2/H3).

    Не индексируется напрямую — используется как контекст при retrieval.
    При поиске: нашли ChildChunk → подтянули его ParentChunk → отдали LLM.
    """
    __tablename__ = "parent_chunks"

    # # Идентификаторы
    # id: Mapped[uuid.UUID] = mapped_column(
    #     UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    # ) # todo переделать в int
    doc_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("document.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Контент
    text: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Позиция в документе
    position_in_doc: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    start_char: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    end_char: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)

    # Структура документа
    section_title: Mapped[Optional[str]] = mapped_column(String(512), nullable=True)
    section_level: Mapped[str] = mapped_column(
        String(16), nullable=False, default=SectionLevel.NONE.value
    )

    # Иерархия заголовков
    headers: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # Служебное
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    # Обогащение
    summary: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )  # 1-2 предложения, генерируется LLM
    context: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )  # место раздела в документе, генерируется LLM

    # Relationships
    document: Mapped["Document"] = relationship(
        "Document",
        back_populates="parent_chunks",
    )
    children: Mapped[list["ChildChunk"]] = relationship(
        "ChildChunk",
        back_populates="parent",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        Index("ix_parent_chunks_doc_position", "doc_id", "position_in_doc"),
    )
