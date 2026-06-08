import logging

from langchain_core.language_models import BaseChatModel

from src.ingestion.summarization.prompts.chunk_context import build_chunk_context_prompt
from src.ingestion.summarization.retry import llm_retry

logger = logging.getLogger(__name__)


class ChunkContextualizer:
    """Генерирует контекст для child chunk в стиле Anthropic Contextual Retrieval."""

    def __init__(self, client: BaseChatModel):
        self.client = client

    async def contextualize(
        self,
        document_summary: str,
        parent_section_title: str | None,
        parent_text: str,
        child_text: str,
        header_breadcrumb: str | None = None,
    ) -> str:
        if not child_text or not child_text.strip():
            raise ValueError("child_text is empty")

        prompt = build_chunk_context_prompt(
            document_summary=document_summary,
            parent_section_title=parent_section_title,
            parent_text=parent_text,
            child_text=child_text,
            header_breadcrumb=header_breadcrumb,
        )

        async for attempt in llm_retry():
            with attempt:
                response = await self.client.ainvoke(prompt)

        logger.info("Chunk context generated, length=%d", len(response.content))
        return response.content.strip()
