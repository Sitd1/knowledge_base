from dataclasses import dataclass, field
from uuid import UUID, uuid4


@dataclass
class ChildChunk:
    """
    Мелкий фрагмент текста — единица поиска.

    Именно child эмбеддится и попадает в векторный индекс. При поиске
    находим релевантные child'ы, а в LLM отдаём их parent'ов — это даёт
    точное попадание + широкий контекст для генерации.
    """
    document_id: UUID  # денормализация: ускоряет фильтр по документу без join'а через parent
    parent_id: UUID
    idx: int  # порядковый номер внутри родительского parent chunk
    content: str  # сырой текст фрагмента

    id: UUID = field(default_factory=uuid4)
    context: str | None = None  # LLM-сгенерированный контекст ("этот фрагмент описывает...")
    # дописывается к content перед эмбеддингом на шаге ENRICHING
