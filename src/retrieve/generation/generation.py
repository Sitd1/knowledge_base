from langchain_core.output_parsers import StrOutputParser
from src.retrieve.dto import ParentChunkResult

from src.retrieve.generation.prompt_templates.system_prompt import NO_CONTEXT_REPLY
from src.retrieve.generation.prompt_templates.context import build_context_block
from src.retrieve.generation.prompt_templates.chat import get_rag_chat_template


class Generator:
    def __init__(self, llm_client):
        self.chain = get_rag_chat_template() | llm_client | StrOutputParser()

    async def generate(self, query: str, chunks: list[ParentChunkResult]) -> str:
        if not chunks:
            return NO_CONTEXT_REPLY

        return await self.chain.ainvoke({
            "context": build_context_block(chunks),
            "query": query,
        })
