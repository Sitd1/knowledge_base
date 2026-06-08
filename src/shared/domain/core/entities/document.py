from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from enum import StrEnum
from uuid import UUID, uuid4
from datetime import datetime, UTC


class DocumentStatus(StrEnum):
    PENDING = "pending"        # Шаг 0: файл принят, ожидает обработки
    PARSING = "parsing"        # Шаг 1: идёт извлечение текста из файла
    CHUNKING = "chunking"      # Шаг 2: текст разбивается на parent и child чанки
    ENRICHING = "enriching"    # Шаг 3: LLM-обогащение (summary документа, summary parent'ов, контекст child'ов)
    EMBEDDING = "embedding"    # Шаг 4: векторизация child чанков
    READY = "ready"            # Шаг 5: всё готово → доступен поиск
    FAILED = "failed"          # Ошибка на любом этапе


@dataclass
class Document:
    collection_id: UUID
    filename: str
    content_hash: str            # SHA-256 для дедупликации и версионирования
    extension: str
    size_bytes: int

    id: UUID = field(default_factory=uuid4)
    status: DocumentStatus = DocumentStatus.PENDING
    summary: str | None = None
    error_message: str | None = None
    meta_info: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    processed_at: datetime | None = None



