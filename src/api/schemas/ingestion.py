from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, Any, Optional
from datetime import datetime


# --- Стримы ---

class StreamCreate(BaseModel):
    stream_name: str = Field(..., min_length=1, max_length=50, examples=["Digital"])

class StreamResponse(BaseModel):
    id: int
    stream_name: str
    model_config = ConfigDict(from_attributes=True)


# --- Стадии ---

class StageCreate(BaseModel):
    stage_name: str = Field(..., min_length=1, max_length=100, examples=["Exploration"])

class StageResponse(BaseModel):
    id: int
    stage_name: str
    stream_id: int
    model_config = ConfigDict(from_attributes=True)

class StageWithStreamResponse(BaseModel):
    """Схема ответа стадии с полной информацией о стриме."""
    id: int
    stage_name: str
    stream_id: int
    stream: StreamResponse
    model_config = ConfigDict(from_attributes=True)


# --- Проекты ---

class ProjectBase(BaseModel):
    project_name: str = Field(..., examples=["Knowledge Base"])
    stage_id: int

class ProjectResponse(ProjectBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


# --- Документы ---

class DocumentResponse(BaseModel):
    """Схема ответа после загрузки или получения документа."""
    id: int
    file_name: str
    content_hash: str
    extension: str
    file_size: Optional[int] = None
    document_type: Optional[str] = None
    stream_id: int
    stage_id: Optional[int] = None
    project_id: Optional[int] = None
    meta_info: Optional[Dict[str, Any]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Чанки (для поиска) ---

class ChunkResponse(BaseModel):
    """Схема для возврата фрагмента текста при поиске."""
    content: str
    chunk_index: int
    similarity: float
    document_id: int
    file_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class KnowledgeSearchRequest(BaseModel):
    """Схема запроса для поиска по базе знаний."""
    query: str = Field(..., description="Поисковый запрос")
    limit: int = Field(default=5, ge=1, le=20, description="Количество результатов")
    min_similarity: float = Field(default=0.0, ge=0.0, le=1.0, description="Минимальный порог сходства")
