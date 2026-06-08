from dataclasses import dataclass, field
from datetime import datetime, UTC
from uuid import UUID, uuid4


@dataclass
class Collection:
    name: str
    embedding_model: str
    id: UUID = field(default_factory=uuid4)
    description: str | None = None
    owner_id: UUID | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
