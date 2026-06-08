import logging

from langchain_core.language_models import BaseChatModel

from src.ingestion.summarization.prompts.document_summary import build_document_summary_prompt
from src.ingestion.summarization.retry import llm_retry

logger = logging.getLogger(__name__)


class DocumentSummarizer:
    """Генерирует краткое резюме документа через LLM."""

    def __init__(self, client: BaseChatModel):
        self.client = client

    async def summarize(self, content_markdown: str) -> str:
        if not content_markdown or not content_markdown.strip():
            raise ValueError("content_markdown is empty")

        prompt = build_document_summary_prompt(content_markdown)

        async for attempt in llm_retry():
            with attempt:
                response = await self.client.ainvoke(prompt)

        logger.info("Document summary generated, length=%d", len(response.content))
        return response.content.strip()
