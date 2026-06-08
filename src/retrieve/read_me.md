```
query (str)
        ↓
HybridSearcher.search()
    ├─ _embed_query(query, top_n)
    ├─ _semantic_search(query, limit)  ─┐
    ├─ _bm25_search(query, limit)      ─┤ ─ rrf_fusion(semantic_hits, bm25_hits, top_n)
 
    └─ _fetch_chunks(ordered_ids)
        ↓
list[ChildChunkResult] топ 50
        ↓
Reranker.rerank(query, chunks, top_n)
    └─ JinaReranker → Jina API
        ↓
list[ChildChunkResult] топ 10
        ↓
ContextExpander.expand(chunks)
    └─ JOIN parent_chunks + documents
        ↓
list[ParentChunkResult]
        ↓
Generator.generate(query, list[ParentChunkResult])
    └─ ChatOpenAI → OpenRouter
        ↓
Answer (str)

# pipeline
class RAGPipeline:
    ...

    async def execute(self, query: str) -> str:
        chunks = await self.searcher.search(query)
        reranked = await self.reranker.rerank(query, chunks)
        context = await self.expander.expand(reranked)
        return await self.generator.generate(query, context)

```