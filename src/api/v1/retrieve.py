import logging

from fastapi import APIRouter, Depends, HTTPException

from src.api.schemas.retrieve import ChatRequest, ChatResponse, ChatSource
from src.shared.domain.core.dependencies.search import get_semantic_search_use_case, get_hyubrid_search_use_case
from src.shared.domain.core.use_cases.search.semantic_search import SemanticSearchUseCase
from src.shared.domain.core.use_cases.search.hybrid_search import HybridSearchUseCase


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/retrieve", tags=["retrieve"])



@router.post("/ask_semantic_search", response_model=ChatResponse)
async def ask_question(
        request: ChatRequest,
        use_case: SemanticSearchUseCase = Depends(get_semantic_search_use_case),
):
    """
    Задает вопрос базе знаний.
    Ищет релевантные куски текста и генерирует ответ с помощью Mistral.
    """
    logger.info(f"Received question: {request.question}")
    try:
        # Формируем input для use case
        result = await use_case.execute(
            query=request.question
        )

        return ChatResponse(
            answer=result.answer,
            sources=[
                ChatSource(
                    parent_chunk_id=source.id,
                    file_name=source.file_name,
                    content=source.text,
                    section_headers=source.headers
                ) for source in result.sources
            ]
        )
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error processing question: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask_hybrid_search", response_model=ChatResponse)
async def ask_question(
        request: ChatRequest,
        use_case: HybridSearchUseCase = Depends(get_hyubrid_search_use_case),
):
    """
    Задает вопрос базе знаний.
    Ищет релевантные куски текста и генерирует ответ с помощью Mistral.
    """
    logger.info(f"Received question: {request.question}")
    try:
        # Формируем input для use case
        result = await use_case.execute(
            query=request.question
        )

        return ChatResponse(
            answer=result.answer,
            sources=[
                ChatSource(
                    file_name=source.file_name,
                    parent_chunk_id=source.id,
                    content=source.text,
                    section_headers=source.headers
                ) for source in result.sources
            ]
        )
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error processing question: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
