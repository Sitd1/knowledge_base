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
    content_markdown: str
