from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.infrastructure.database.models.document import Stream
from src.shared.infrastructure.database.repositories.base import BaseRepository


class StreamRepository(BaseRepository[Stream]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Stream)

    async def get_all(self) -> List[Stream]:
        """Получить список всех стримов."""
        stmt = select(Stream).order_by(Stream.stream_name)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_name(self, stream_name: str) -> Optional[Stream]:
        """Получить стрим по имени."""
        stmt = select(Stream).where(Stream.stream_name == stream_name)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, stream_name: str) -> Stream:
        """Создать новый стрим."""
        stream = Stream(stream_name=stream_name)
        return await self.add(stream)
