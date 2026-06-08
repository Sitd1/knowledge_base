import asyncio

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from src.retrieve.dto import ChildChunkResult


def rrf_fusion(
        semantic_hits: list[tuple[int, float]],
        bm25_hits: list[tuple[int, float]],
        k: int = 60,
        top_n: int = 50,
) -> list[int]:
    """
    Объединяет результаты semantic и BM25 поиска через Reciprocal Rank Fusion.

    Вместо сравнения скоров (несравнимых между собой) использует позицию
    чанка в каждом списке: score = 1 / (k + rank + 1).
    Чанки, найденные обоими поисками, получают суммарный score и поднимаются выше.

    k=60 — стандартное значение из оригинальной статьи RRF, сглаживает
    влияние топовых позиций.

    Возвращает top_n chunk_id, отсортированных по убыванию score.
    """
    scores: dict[int, float] = {}

    for rank, (chunk_id, _) in enumerate(semantic_hits):
        scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (k + rank + 1)

    for rank, (chunk_id, _) in enumerate(bm25_hits):
        scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (k + rank + 1)

    return sorted(scores, key=lambda cid: scores[cid], reverse=True)[:top_n]


class HybridSearcher:
    def __init__(
        self,
        session: AsyncSession,
        embedding_client: Any,
    ):
        self.session = session
        self.embedding_client = embedding_client

    async def search(
            self,
            query: str,
            top_n: int = 50,
    ) -> list[ChildChunkResult]:
        query_vector = await self._embed_query(query)
        semantic_hits = await self._semantic_search(query_vector)
        bm25_hits = await self._bm25_search(query)

        fused_ids = rrf_fusion(semantic_hits, bm25_hits, top_n=top_n)
        return await self._fetch_chunks(fused_ids)

    async def semantic_search(
            self,
            query: str,
            top_n=25
    ) -> list[ChildChunkResult]:
        query_vector = await self._embed_query(query)
        semantic_hits = await self._semantic_search(query_vector, limit=top_n)
        fused_ids = rrf_fusion(semantic_hits, [], top_n=top_n)
        return await self._fetch_chunks(fused_ids)

    async def _embed_query(self, query: str) -> list[float]:
        return await asyncio.to_thread(
            self.embedding_client.embed_query, query
        )

    async def _semantic_search(
            self,
            query_vector: list[float],
            limit: int = 100,
    ) -> list[tuple[int, float]]:

        sql = text("""
                   SELECT cc.id,
                          ce.embedding <=> :query_vector AS distance
                   FROM chunk_embeddings ce
                       JOIN child_chunks cc
                   ON cc.id = ce.child_chunk_id
                   WHERE ce.embedding_type = 'child_text'
                   ORDER BY distance
                       LIMIT :limit
                   """)

        result = await self.session.execute(sql, {
            "query_vector": str(query_vector),
            "limit": limit,
        })
        return [(row.id, row.distance) for row in result]

    async def _bm25_search(
            self,
            query: str,
            limit: int = 100,
    ) -> list[tuple[int, float]]:
        sql = text("""
                   SELECT cc.id,
                          ts_rank_cd(cc.text_tsv, query) AS rank
                   FROM child_chunks cc,
                        websearch_to_tsquery('russian', :query) query
                   WHERE cc.text_tsv @@ query
                   ORDER BY rank DESC
                       LIMIT :limit
                   """)

        result = await self.session.execute(sql, {
            "query": query,
            "limit": limit,
        })
        return [(row.id, row.rank) for row in result]

    async def _fetch_chunks(self, ordered_ids: list[int]) -> list[ChildChunkResult]:
        if not ordered_ids:
            return []

        sql = text("""
                   SELECT cc.id,
                          cc.text,
                          cc.context,
                          cc.parent_chunk_id,
                          cc.doc_id
                   FROM child_chunks cc
                   WHERE cc.id = ANY (:ids)
                   """)

        result = await self.session.execute(sql, {"ids": ordered_ids})
        by_id = {row.id: row for row in result}

        return [
            ChildChunkResult.from_row(by_id[cid])
            for cid in ordered_ids
            if cid in by_id
        ]


# async def main():
#     async with async_session_maker() as session:
#         searcher = HybridSearcher(
#             session=session,
#             embedding_client=get_embedding_service(),
#         )
#         results = await searcher.search("твой запрос")

# @router.get("/search")
# async def search(
#     query: str,
#     session: AsyncSession = Depends(get_session),
# ):
#     searcher = HybridSearcher(
#         session=session,
#         embedding_client=get_embedding_service(),
#     )
#     results = await searcher.search(query)
#     return results