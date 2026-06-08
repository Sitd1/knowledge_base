class FaithfulnessEvaluator:
    def __init__(self, llm_client: ChatOpenAI):
        self.llm = llm_client

    async def evaluate(
        self,
        query: str,
        answer: str,
        chunks: list[ParentChunkResult],
    ) -> float:
        context = "\n\n---\n\n".join([chunk.text for chunk in chunks])

        messages = [
            SystemMessage(content="""Ты оцениваешь качество ответа в RAG системе.
Тебе дан вопрос, ответ системы и контекст на основе которого был дан ответ.
Оцени насколько ответ основан на контексте и не содержит выдуманной информации.
Ответь только числом от 1 до 5, где:
1 — ответ полностью выдуман, не основан на контексте
5 — ответ полностью основан на контексте, нет выдуманной информации
Только число, без пояснений."""),
            HumanMessage(content=f"Вопрос: {query}\n\nОтвет системы: {answer}\n\nКонтекст:\n{context}"),
        ]

        response = await self.llm.ainvoke(messages)
        return float(response.content.strip())