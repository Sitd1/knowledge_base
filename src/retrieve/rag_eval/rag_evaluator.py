# для оценки нужна сильная модель

@dataclass
class EvaluationResult:
    query: str
    context_recall: float
    faithfulness: float
    answer_relevancy: float
    context_precision: float

    @property
    def average(self) -> float:
        return (
            self.context_recall +
            self.faithfulness +
            self.answer_relevancy +
            self.context_precision
        ) / 4


class RAGEvaluator:
    def __init__(
        self,
        pipeline: RAGPipeline,
        llm_client: ChatOpenAI,
    ):
        self.pipeline = pipeline
        self.context_recall = ContextRecallEvaluator(llm_client)
        self.faithfulness = FaithfulnessEvaluator(llm_client)
        self.answer_relevancy = AnswerRelevancyEvaluator(llm_client)
        self.context_precision = ContextPrecisionEvaluator(llm_client)

    async def evaluate_single(
        self,
        query: str,
        expected_answer: str,
    ) -> EvaluationResult:
        chunks = await self.pipeline.searcher.search(query)
        reranked = await self.pipeline.reranker.rerank(query, chunks)
        context = await self.pipeline.expander.expand(reranked)
        answer = await self.pipeline.generator.generate(query, context)

        scores = await asyncio.gather(
            self.context_recall.evaluate(query, expected_answer, context),
            self.faithfulness.evaluate(query, answer, context),
            self.answer_relevancy.evaluate(query, answer),
            self.context_precision.evaluate(query, expected_answer, context),
        )

        return EvaluationResult(
            query=query,
            context_recall=scores[0],
            faithfulness=scores[1],
            answer_relevancy=scores[2],
            context_precision=scores[3],
        )

    async def evaluate_dataset(
        self,
        dataset: list[tuple[str, str]],  # (query, expected_answer)
    ) -> list[EvaluationResult]:
        return await asyncio.gather(*[
            self.evaluate_single(query, expected_answer)
            for query, expected_answer in dataset
        ])