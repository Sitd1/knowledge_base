import logging

from langchain_core.language_models import BaseChatModel

from src.ingestion.summarization.prompts.chunk_summary import build_chunk_summary_prompt
from src.ingestion.summarization.retry import llm_retry

logger = logging.getLogger(__name__)


class ChunkSummarizer:
    """Генерирует краткое резюме parent chunk через LLM."""

    def __init__(self, client: BaseChatModel):
        self.client = client

    async def summarize(
        self,
        chunk_text: str,
        section_title: str | None = None,
    ) -> str:
        if not chunk_text or not chunk_text.strip():
            raise ValueError("chunk_text is empty")

        prompt = build_chunk_summary_prompt(chunk_text, section_title)

        async for attempt in llm_retry():
            with attempt:
                response = await self.client.ainvoke(prompt)

        logger.info("Chunk summary generated, length=%d", len(response.content))
        return response.content.strip()
