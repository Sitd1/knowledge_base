import logging
from dataclasses import dataclass
from typing import Any
from src.shared.config import llm_config  # ToDo убрать

logger = logging.getLogger(__name__)


@dataclass
class AnswerQuestionInput:
    """Входные данные для use case"""
    question: str
    limit: int = 10
    min_similarity: float = 0.0

    def validate(self) -> None:
        """Валидация входных данных"""
        if not self.question or not self.question.strip():
            raise ValueError("Question cannot be empty")
        if self.limit < llm_config.min_limit or self.limit > llm_config.max_limit:
            raise ValueError(f"Limit must be between {llm_config.min_limit} and {llm_config.max_limit}")
        if not 0.0 <= self.min_similarity <= 1.0:
            raise ValueError("Min similarity must be between 0.0 and 1.0")


@dataclass
class AnswerSource:
    """Источник информации для ответа"""
    file_name: str
    content: str
    chunk_index: int
    similarity_score: float
    document_id: int


@dataclass
class AnswerQuestionOutput:
    """Результат работы use case"""
    answer: str
    sources: list[AnswerSource] # чанки, более подробно
    question: str
    chunks_found: int


class AnswerQuestionUseCase:
    """Use case для ответа на вопросы по базе знаний"""
    
    def __init__(self, vector_store: Any, rag_service: Any):
        self.vector_store = vector_store
        self.rag_service = rag_service

    async def execute(self, input_data: AnswerQuestionInput) -> AnswerQuestionOutput:
        """Выполняет поиск релевантных чанков и генерирует ответ"""
        input_data.validate()
        logger.debug(f"Answering question: {input_data.question}")

        # Поиск релевантных чанков
        search_results = await self.vector_store.search(
            input_data.question, 
            limit=input_data.limit
        )
        
        # Генерация ответа
        answer = await self.rag_service.answer_question(
            input_data.question, 
            search_results
        )

        # Формирование источников
        sources = [
            AnswerSource(
                file_name=chunk.document.file_name,
                content=chunk.content_markdown,
                chunk_index=chunk.chunk_index,
                similarity_score=float(score),
                document_id=chunk.document_id
            )
            for chunk, score in search_results
        ]

        return AnswerQuestionOutput(
            answer=answer,
            sources=sources,
            question=input_data.question,
            chunks_found=len(search_results)
        )