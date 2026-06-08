from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParseResult:
    """Результат парсинга файла. DTO, не доменная сущность."""
    content_markdown: str
    extension: str
    size_bytes: int
    meta_info: dict[str, Any] = field(default_factory=dict)
