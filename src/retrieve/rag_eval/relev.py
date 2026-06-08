class AnswerRelevancyEvaluator:
    def __init__(self, llm_client: ChatOpenAI):
        self.llm = llm_client

    async def evaluate(
        self,
        query: str,
        answer: str,
    ) -> float:
        messages = [
            SystemMessage(content="""Ты оцениваешь качество ответа в RAG системе.
Тебе дан вопрос и ответ системы.
Оцени насколько ответ релевантен вопросу.
Ответь только числом от 1 до 5, где:
1 — ответ совсем не отвечает на вопрос
5 — ответ полностью и точно отвечает на вопрос
Только число, без пояснений."""),
            HumanMessage(content=f"Вопрос: {query}\n\nОтвет системы: {answer}"),
        ]

        response = await self.llm.ainvoke(messages)
        return float(response.content.strip())