from dataclasses import dataclass, field
from datetime import datetime, UTC
from uuid import UUID


@dataclass
class Embedding:
    """
    Векторное представление child chunk'а.

    1:1 с ChildChunk — child_id одновременно и FK, и PK.
    Хранит модель, которой был сгенерирован вектор: при смене embedder'а
    старые векторы несовместимы с новыми запросами и подлежат пересчёту.
    """
    child_id: UUID  # 1:1 с ChildChunk, child_id — и FK, и PK
    vector: list[float]
    model: str  # имя/версия embedding-модели, напр. "text-embedding-3-large"
    dim: int  # размерность вектора — денормализация для быстрой валидации

    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
