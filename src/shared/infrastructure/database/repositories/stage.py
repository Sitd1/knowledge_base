from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from src.shared.infrastructure.database.models.document import Stage
from src.shared.infrastructure.database.repositories.base import BaseRepository


class StageRepository(BaseRepository[Stage]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Stage)

    async def get_all(self) -> List[Stage]:
        """Получить список всех стадий."""
        stmt = (
            select(Stage)
            .options(joinedload(Stage.stream))
            .order_by(Stage.stream_id, Stage.stage_name)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_by_stream(self, stream_id: int) -> List[Stage]:
        """Получить список всех стадий для конкретного стрима."""
        stmt = (
            select(Stage)
            .where(Stage.stream_id == stream_id)
            .options(joinedload(Stage.stream))
            .order_by(Stage.stage_name)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_name(self, stream_id: int, stage_name: str) -> Optional[Stage]:
        """Получить стадию по имени внутри стрима."""
        stmt = select(Stage).where(
            Stage.stream_id == stream_id,
            Stage.stage_name == stage_name
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, stream_id: int, stage_name: str) -> Stage:
        """Создать новую стадию."""
        stage = Stage(stream_id=stream_id, stage_name=stage_name)
        return await self.add(stage)
