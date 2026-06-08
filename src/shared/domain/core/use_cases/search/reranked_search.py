from typing import Any, NamedTuple


class SearchResult(NamedTuple):
    answer: str
    sources: list[Any]

class RerankedSearchUseCase:
    def __init__(
        self,
        searcher: Any,
        reranker: Any,
        expander: Any,
        generator: Any,
    ):
        self.searcher = searcher
        self.reranker = reranker
        self.expander = expander
        self.generator = generator

    async def execute(self, query: str) -> SearchResult:
        chunks = await self.searcher.search(query)
        reranked = await self.reranker.rerank(query, chunks)
        context = await self.expander.expand(reranked)
        answer = await self.generator.generate(query, context)
        return SearchResult(answer=answer, sources=context)

