from dataclasses import dataclass, field
from uuid import UUID, uuid4


@dataclass
class ParentChunk:
    """
    Крупный смысловой блок документа (раздел/глава).

    Не эмбеддится и не ищется напрямую — найденные child chunks
    указывают на свой parent, и именно parent отдаётся в LLM как контекст.
    Идея: искать по точному (child), отдавать модели широкий контекст (parent).
    """
    document_id: UUID
    idx: int  # порядковый номер в документе (для сортировки и реконструкции)
    content: str  # сырой текст блока

    id: UUID = field(default_factory=uuid4)
    summary: str | None = None  # LLM-summary блока, заполняется на шаге ENRICHING
