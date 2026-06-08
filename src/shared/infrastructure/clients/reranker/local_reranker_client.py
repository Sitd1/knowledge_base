# from dataclasses import dataclass
# from sentence_transformers import CrossEncoder
#
#
# @dataclass
# class RerankResult:
#     index: int
#     score: float
#
#
# class BGEReranker:
#     """
#     Локальный reranker на базе BAAI/bge-reranker-v2-m3.
#     Совместим с интерфейсом JinaReranker.
#
#     Использование:
#         reranker = BGEReranker()
#         results = await reranker.rerank(query, documents, top_n=5)
#     """
#
#     DEFAULT_MODEL = "BAAI/bge-reranker-v2-m3"
#
#     def __init__(
#         self,
#         model_name: str = DEFAULT_MODEL,
#         device: str | None = None,  # None = автовыбор (cuda если есть, иначе cpu)
#         max_length: int = 512,
#     ):
#         self.model_name = model_name
#         self.max_length = max_length
#         self._model: CrossEncoder | None = None
#         self._device = device
#
#     @property
#     def model(self) -> CrossEncoder:
#         """Ленивая инициализация — модель загружается при первом вызове."""
#         if self._model is None:
#             self._model = CrossEncoder(
#                 self.model_name,
#                 max_length=self.max_length,
#                 device=self._device,
#             )
#         return self._model
#
#     async def rerank(
#         self,
#         query: str,
#         documents: list[str],
#         top_n: int = 10,
#     ) -> list[RerankResult]:
#         """
#         Переранжирует документы по релевантности запросу.
#
#         Args:
#             query: Поисковый запрос пользователя.
#             documents: Список текстов документов.
#             top_n: Сколько лучших результатов вернуть.
#
#         Returns:
#             Список RerankResult отсортированный по убыванию score,
#             длиной min(top_n, len(documents)).
#         """
#         if not documents:
#             return []
#
#         pairs = [(query, doc) for doc in documents]
#
#         # CrossEncoder.predict — синхронный, но для совместимости с async-интерфейсом
#         # достаточно просто вызвать его здесь; при необходимости можно обернуть
#         # в asyncio.to_thread для не-блокирующего выполнения в event loop.
#         scores: list[float] = self.model.predict(pairs, show_progress_bar=False).tolist()
#
#         results = [
#             RerankResult(index=i, score=score)
#             for i, score in enumerate(scores)
#         ]
#         results.sort(key=lambda r: r.score, reverse=True)
#
#         return results[:top_n]
#
#
# def get_reranker_client() -> BGEReranker:
#     return BGEReranker()
