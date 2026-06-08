from typing import Any, NamedTuple


class SearchResult(NamedTuple):
    answer: str
    sources: list[Any]

class SemanticSearchUseCase:
    def __init__(
        self,
        searcher: Any,
        expander: Any,
        generator: Any,
    ):
        self.searcher = searcher
        self.expander = expander
        self.generator = generator

    async def execute(self, query: str) -> SearchResult:
        chunks = await self.searcher.semantic_search(query, top_n=25)
        context = await self.expander.expand(chunks)
        answer = await self.generator.generate(query, context)
        return SearchResult(answer=answer, sources=context)


