from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ChunkType(str, Enum):
    DEFINITION   = "definition"
    INSTRUCTION  = "instruction"
    EXAMPLE      = "example"
    FACT         = "fact"
    LEGAL_CLAUSE = "legal_clause"
    FAQ          = "faq"
    OTHER        = "other"


class SectionLevel(str, Enum):
    H1   = "h1"
    H2   = "h2"
    H3   = "h3"
    H4   = "h4"
    H5   = "h5"
    NONE = "none"

    @property
    def md_prefix(self) -> str:
        """``'## '`` for H2, etc. Empty string for NONE."""
        if self is SectionLevel.NONE:
            return ""
        return "#" * int(self.value[1:]) + " "

    @property
    def langchain_key(self) -> str:
        """``'Header 2'`` for H2, etc. Empty string for NONE."""
        if self is SectionLevel.NONE:
            return ""
        return f"Header {self.value[1:]}"

    @classmethod
    def from_langchain_key(cls, key: str) -> SectionLevel:
        """``'Header 2'`` -> ``SectionLevel.H2``."""
        for member in cls:
            if member is not cls.NONE and member.langchain_key == key:
                return member
        return cls.NONE


@dataclass
class DocumentChunk:
    """Бизнес-сущность фрагмента документа"""
    content: str
    chunk_index: int
    document_id: Optional[int] = None
    embedding: Optional[list[float]] = None # ToDo перенести (вынести)
    id: Optional[int] = None

    @property
    def token_count(self) -> int:
        """Примерное количество токенов (для LLM limits)"""
        return len(self.content.split())

    @property
    def is_embedded(self) -> bool:
        """Проверка, есть ли эмбеддинг"""
        return self.embedding is not None and len(self.embedding) > 0

    def validate_content(self) -> None:
        """Валидация контента чанка"""
        if not self.content or not self.content.strip():
            raise ValueError("Chunk content cannot be empty")
        if len(self.content) < 10:
            raise ValueError("Chunk too short (min 10 characters)")
        if len(self.content) > 5000:
            raise ValueError("Chunk too long (max 5000 characters)")


@dataclass
class ParentChunkEntity:
    """Бизнес-сущность parent chunk (крупный фрагмент документа)."""
    doc_id: int
    text: str
    position_in_doc: int
    start_char: Optional[int] = None
    end_char: Optional[int] = None
    section_level: SectionLevel = SectionLevel.NONE
    section_title: Optional[str] = None
    headers: Optional[dict[str, str]] = None

    @property
    def header_breadcrumb(self) -> str | None:
        if not self.headers:
            return None
        return " > ".join(self.headers.values())

    @property
    def token_count(self) -> int:
        return len(self.text.split())

    def validate(self) -> None:
        if not self.text or not self.text.strip():
            raise ValueError("Parent chunk text cannot be empty")
        if self.position_in_doc < 0:
            raise ValueError("position_in_doc must be non-negative")
        if self.start_char is not None and self.end_char is not None:
            if self.start_char >= self.end_char:
                raise ValueError("start_char must be less than end_char")


@dataclass
class ChildChunkEntity:
    """Бизнес-сущность child chunk (маленький фрагмент для поиска)."""

    parent_chunk_id: int
    doc_id: int
    text: str
    position_in_parent: int

    @property
    def token_count(self) -> int:
        return len(self.text.split())

    def validate(self) -> None:
        if not self.text or not self.text.strip():
            raise ValueError("Child chunk text cannot be empty")
        if self.position_in_parent < 0:
            raise ValueError("position_in_parent must be non-negative")
