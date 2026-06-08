from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from src.shared.infrastructure.database.models.document import Project, Stage
from src.shared.infrastructure.database.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Project)

    async def get_all(
            self,
            stream_id: Optional[int] = None,
            stage_id: Optional[int] = None
    ) -> List[Project]:
        """Получить список проектов с опциональной фильтрацией."""
        stmt = select(Project).options(
            joinedload(Project.stage).joinedload(Stage.stream)
        )

        if stage_id:
            stmt = stmt.where(Project.stage_id == stage_id)
        elif stream_id:
            stmt = stmt.join(Stage).where(Stage.stream_id == stream_id)

        stmt = stmt.order_by(Project.project_name)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_name(self, stage_id: int, project_name: str) -> Optional[Project]:
        """Получить проект по имени внутри стадии."""
        stmt = select(Project).where(
            Project.stage_id == stage_id,
            Project.project_name == project_name
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, stage_id: int, project_name: str) -> Project:
        """Создать новый проект."""
        project = Project(stage_id=stage_id, project_name=project_name)
        return await self.add(project)
