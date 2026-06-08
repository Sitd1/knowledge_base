from typing import Any

from src.retrieve.dto import ChildChunkResult


class Reranker:
    def __init__(self, reranker: Any):
        self.reranker = reranker

    async def rerank(
        self,
        query: str,
        chunks: list[ChildChunkResult],
        top_n: int = 10,
    ) -> list[ChildChunkResult]:
        documents = [f"{chunk.context}\n\n{chunk.text}" for chunk in chunks]
        results = await self.reranker.rerank(query, documents, top_n=top_n)
        return [chunks[r.index] for r in results]
