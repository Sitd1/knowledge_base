# import httpx
# from dataclasses import dataclass
# from src.shared.config.reranker_config import reranker_config
#
#
# @dataclass
# class RerankResult:
#     index: int
#     relevance_score: float
#
#
# class JinaReranker:
#     def __init__(
#             self, api_key: str,
#             model: str = "jina-reranker-v3",
#             url: str = "https://api.jina.ai/v1/rerank",
#             top_n: int = None,
#             timeout: float = 60.0
#     ):
#         self.api_key = api_key
#         self.model = model
#         self.url = url
#         self.top_n = top_n
#         self.timeout = timeout
#
#     async def rerank(
#         self,
#         query: str,
#         documents: list[str],
#         top_n: int = None,
#     ) -> list[RerankResult]:
#
#         if top_n is None:
#             top_n = self.top_n
#             if self.top_n is None:
#                 self.top_n = 10
#                 top_n = self.top_n
#
#         async with httpx.AsyncClient(timeout=self.timeout) as client:
#             response = await client.post(
#                 self.url,
#                 headers={"Authorization": f"Bearer {self.api_key}"},
#                 json={
#                     "model": self.model,
#                     "query": query,
#                     "documents": documents,
#                     "top_n": top_n,
#                     "return_documents": False,
#                 },
#             )
#             response.raise_for_status()
#             data = response.json()
#
#         return [
#             RerankResult(
#                 index=r["index"],
#                 relevance_score=r["relevance_score"],
#             )
#             for r in data["results"]
#         ]
#
# def get_reranker_client() -> JinaReranker:
#     """Создаёт настроенный LLM-клиент из конфигурации."""
#     return JinaReranker(
#         api_key=reranker_config.api_key.get_secret_value(),
#         model=reranker_config.model,
#         url=reranker_config.base_url,
#         top_n=reranker_config.top_n,
#         timeout=reranker_config.timeout,
#     )
#
#
# if __name__ == "__main__":
#     reranker_client = get_jina_reranker_client()
#     print(reranker_client)