from dataclasses import dataclass
from uuid import UUID


@dataclass
class DocumentContent:
    """
    Сырой извлечённый текст документа в формате Markdown.

    Отделён от Document, потому что:
    - тяжёлый (мегабайты), не нужен при большинстве операций со списком документов
    - имеет другой паттерн доступа: записывается один раз на этапе parsing,
      читается на этапе chunking, дальше почти не нужен
    """
    document_id: UUID  # 1:1 с Document, document_id — и FK, и PK
    markdown: str
    raw_bytes: bytes | None = None  # новое поле

    def __post_init__(self) -> None:
        if self.markdown is None and self.raw_bytes is None:
            raise ValueError("DocumentContent: нужно хотя бы одно из markdown/raw_bytes")
