from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional

class ChatSource(BaseModel):
    """Схема источника информации для ответа."""
    file_name: str = Field(..., description="Имя файла источника")
    parent_chunk_id: int = Field(..., description="ID parent chunk")
    section_headers: str = Field(..., description="Иерархия заголовков")
    content: str = Field(..., description="Фрагмент текста из источника")

    model_config = ConfigDict(from_attributes=True)

class ChatRequest(BaseModel):
    """Схема запроса в чат."""
    question: str = Field(..., description="Вопрос пользователя")

class ChatResponse(BaseModel):
    """Схема ответа чата."""
    answer: str = Field(..., description="Ответ, сгенерированный нейросетью")
    sources: List[ChatSource] = Field(default_factory=list, description="Список использованных источников")

    model_config = ConfigDict(from_attributes=True)
