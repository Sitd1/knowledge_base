class ContextPrecisionEvaluator:
    def __init__(self, llm_client: ChatOpenAI):
        self.llm = llm_client

    async def evaluate(
        self,
        query: str,
        expected_answer: str,
        chunks: list[ParentChunkResult],
    ) -> float:
        context = "\n\n---\n\n".join([chunk.text for chunk in chunks])

        messages = [
            SystemMessage(content="""Ты оцениваешь качество поиска в RAG системе.
Тебе дан вопрос, правильный ответ и найденный контекст.
Оцени какая доля найденного контекста действительно нужна для ответа на вопрос.
Ответь только числом от 1 до 5, где:
1 — весь контекст лишний, не относится к вопросу
5 — весь контекст релевантен, нет лишней информации
Только число, без пояснений."""),
            HumanMessage(content=f"Вопрос: {query}\n\nПравильный ответ: {expected_answer}\n\nНайденный контекст:\n{context}"),
        ]

        response = await self.llm.ainvoke(messages)
        return float(response.content.strip())