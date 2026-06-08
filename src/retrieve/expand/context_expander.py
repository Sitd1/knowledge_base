from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from src.retrieve.dto import ChildChunkResult, ParentChunkResult


class ContextExpander:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def expand(self, chunks: list[ChildChunkResult]) -> list[ParentChunkResult]:
        parent_ids = list({chunk.parent_chunk_id for chunk in chunks})

        sql = text("""
            SELECT
                pc.id,
                pc.text,
                pc.headers,
                d.file_name
            FROM parent_chunks as pc
            JOIN document as d ON d.id = pc.doc_id
            WHERE pc.id = ANY(:parent_ids)
        """)

        result = await self.session.execute(sql, {"parent_ids": parent_ids})
        return [ParentChunkResult.from_row(row) for row in result]
