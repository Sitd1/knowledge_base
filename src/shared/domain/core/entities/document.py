from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from enum import Enum



class DocumentStatus(str, Enum):
    PENDING = "pending"                # Шаг 0: файл принят, ожидает экстракции
    EXTRACTED = "extracted"            # Шаг 1: текст извлечён (content_markdown)
    TEXT_PROCESSED = "text_processed"  # Шаг 2: parent chunks созданы
    CHUNKED = "chunked"               # Шаг 5: child chunks созданы → готов к обогащению и векторизации
    COMPLETED = "completed"            # Шаг 7: эмбеддинги созданы → доступен поиск
    FAILED = "failed"                  # Ошибка на любом этапе


@dataclass
class ExtractedDocument:
    """Ответственность: извлечение данных из файла"""
    file_name: str
    content_markdown: str  # извлеченный текст в формате Markdown
    extension: str
    file_size: int
    meta_info: Dict[str, Any] = field(default_factory=dict)


@dataclass
class UploadedDocument:
    """
    Бизнес-сущность документа.
    Ответственность: бизнес-логика загрузки
    Создается: из ExtractedDocument + бизнес-параметры
    Содержит: все из ExtractedDocument + stream_name, stage_name, project_name, status
    """
    file_name: str
    content_markdown: str  # извлеченный текст в формате Markdown
    content_hash: str  # SHA-256 для дедупликации
    extension: str
    file_size: int  # Полезно для быстрой проверки перед хэшированием
    meta_info: Dict[str, Any] = field(default_factory=dict)

    # Группы и прочее
    stream_name: Optional[str] = None  # ERP/QA...
    stage_name: Optional[str] = None  # stage
    project_name: Optional[str] = None
    # Статусы
    status: DocumentStatus = DocumentStatus.PENDING

    # Метаданные (могут содержать ID из БД, если объект уже сохранен)
    # id: Optional[int] = None
    # created_at: datetime = field(default_factory=datetime.now)

    @classmethod
    def from_extracted(
            cls,
            extracted: ExtractedDocument,
            stream_name: str,
            content_hash: str,
            stage_name: Optional[str] = None,
            project_name: Optional[str] = None,
            meta_info: Optional[Dict[str, Any]] = None
    ) -> "UploadedDocument":
        """Создает UploadedDocument из ExtractedDocument"""
        return cls(
            file_name=extracted.file_name,
            content_markdown=extracted.content_markdown,  # text
            content_hash=content_hash,
            extension=extracted.extension,
            file_size=extracted.file_size,
            meta_info={**extracted.meta_info, **(meta_info or {})},
            stream_name=stream_name,
            stage_name=stage_name,
            project_name=project_name,
            status=DocumentStatus.EXTRACTED
        )


