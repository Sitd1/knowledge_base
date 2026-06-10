import asyncio
from dataclasses import dataclass

import httpx

from src.shared.config.reranker_config import reranker_config


@dataclass
class RerankResult:
    index: int
    relevance_score: float


class OpenRouterReranker:
    """Reranker через OpenRouter API (POST /api/v1/rerank).

    langchain_cohere.CohereRerank несовместим с OpenRouter: SDK Cohere
    добавляет путь v2/rerank к base_url, а OpenRouter использует /api/v1/rerank.
    """

    def __init__(
        self,
        api_key: str,
        model: str,
        url: str = "https://openrouter.ai/api/v1/rerank",
        top_n: int | None = None,
        timeout: float = 60.0,
    ):
        self.api_key = api_key
        self.model = model
        self.url = url
        self.top_n = top_n
        self.timeout = timeout

    async def rerank(
        self,
        query: str,
        documents: list[str],
        top_n: int | None = None,
    ) -> list[RerankResult]:
        if not documents:
            return []

        if top_n is None:
            top_n = self.top_n or 10

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                self.url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "query": query,
                    "documents": documents,
                    "top_n": top_n,
                },
            )
            response.raise_for_status()
            data = response.json()

        if "error" in data:
            error = data["error"]
            message = error.get("message", error) if isinstance(error, dict) else error
            raise RuntimeError(f"Rerank API error: {message}")

        return [
            RerankResult(
                index=r["index"],
                relevance_score=r["relevance_score"],
            )
            for r in data["results"]
        ]


def get_reranker_client() -> OpenRouterReranker:
    """Создаёт настроенный reranker-клиент из конфигурации."""
    return OpenRouterReranker(
        api_key=reranker_config.api_key.get_secret_value(),
        model=reranker_config.model,
        url=reranker_config.base_url,
        top_n=reranker_config.top_n,
        timeout=reranker_config.timeout,
    )


if __name__ == "__main__":
    async def main() -> None:
        reranker = get_reranker_client()

        query = "What is retrieval-augmented generation?"
        docs = [
            "The Eiffel Tower is located in Paris, France.",
            "RAG combines retrieval with LLM generation to ground answers in external data.",
            "Python is a high-level programming language.",
            "Reranking re-scores retrieved documents using a cross-encoder for better precision.",
            "The capital of Japan is Tokyo.",
        ]

        results = await reranker.rerank(query, docs)

        print(f"Query: {query}\n")
        for i, result in enumerate(results, 1):
            print(f"{i}. score={result.relevance_score:.4f}  {docs[result.index]}")

    asyncio.run(main())

