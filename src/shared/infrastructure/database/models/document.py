from sqlalchemy import String, ForeignKey, DateTime, func, UniqueConstraint, Integer, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from datetime import datetime
from typing import List, Optional

from src.shared.infrastructure.database.models.base import Base
class Stream(Base):
    """Таблица для хранения стримов."""
    __tablename__ = "stream"
    
    stream_name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    
    stages: Mapped[List["Stage"]] = relationship(
        "Stage",
        back_populates="stream",
        cascade="all, delete-orphan"
    )
    documents: Mapped[List["Document"]] = relationship(
        "Document",
        back_populates="stream"
    )

    def __repr__(self) -> str:
        return f"<Stream(id={self.id}, name='{self.stream_name}')>"


class Stage(Base):
    """Таблица для хранения фаз (стадий) стримов."""
    __tablename__ = "stage"
    __table_args__ = (
        UniqueConstraint("stream_id", "stage_name", name="uq_stream_stage"),
    )

    stage_name: Mapped[str] = mapped_column(String(100), nullable=False)
    stream_id: Mapped[int] = mapped_column(
        ForeignKey("stream.id", ondelete="CASCADE"),
        nullable=False
    )
    
    stream: Mapped["Stream"] = relationship("Stream", back_populates="stages")
    projects: Mapped[List["Project"]] = relationship(
        "Project",
        back_populates="stage",
        cascade="all, delete-orphan"
    )
    documents: Mapped[List["Document"]] = relationship(
        "Document",
        back_populates="stage"
    )

    def __repr__(self) -> str:
        return f"<Stage(id={self.id}, name='{self.stage_name}', stream_id={self.stream_id})>"


class Project(Base):
    """Таблица для хранения проектов, привязанных к фазам стримов."""
    project_name: Mapped[str] = mapped_column(String(255), nullable=False)

    stage_id: Mapped[int] = mapped_column(
        ForeignKey("stage.id", ondelete="CASCADE"),
        nullable=False
    )
    
    stage: Mapped["Stage"] = relationship("Stage", back_populates="projects")
    documents: Mapped[List["Document"]] = relationship("Document", back_populates="project")

    def __repr__(self) -> str:
        return f"<Project(id={self.id}, name='{self.project_name}', stage_id={self.stage_id})>"


class Document(Base):
    """Таблица для хранения информации о загруженных файлах."""
    
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    extension: Mapped[str] = mapped_column(String(10), nullable=False)
    file_size: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    document_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    content_markdown: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # Обогащение
    summary: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )  # 3-5 предложений, генерируется LLM

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    meta_info: Mapped[dict] = mapped_column(JSONB, server_default='{}', nullable=True)

    # Связи с иерархией
    stream_id: Mapped[int] = mapped_column(
        ForeignKey("stream.id", ondelete="RESTRICT"),
        nullable=False
    )
    stage_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("stage.id", ondelete="RESTRICT"),
        nullable=True
    )
    project_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("project.id", ondelete="SET NULL"),
        nullable=True
    )

    stream: Mapped["Stream"] = relationship("Stream", back_populates="documents")
    stage: Mapped[Optional["Stage"]] = relationship("Stage", back_populates="documents")
    project: Mapped[Optional["Project"]] = relationship("Project", back_populates="documents")
    
    parent_chunks: Mapped[List["ParentChunk"]] = relationship(
        "ParentChunk",
        back_populates="document",
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Document(id={self.id}, file_name='{self.file_name}')>"
