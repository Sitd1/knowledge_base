from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.infrastructure.database.async_connection.session import get_session
from src.retrieve.search.hybrid_search import HybridSearcher
from src.retrieve.expand.context_expander import ContextExpander
from src.retrieve.generation.generation import Generator
from src.shared.infrastructure.clients.embedding.embedding import get_embedding_service
from src.shared.infrastructure.clients.llm import get_llm_client

from src.shared.domain.core.use_cases.search.semantic_search import SemanticSearchUseCase
from src.shared.domain.core.use_cases.search.hybrid_search import HybridSearchUseCase


async def get_semantic_search_use_case(
    session: AsyncSession = Depends(get_session),
    embedding_client = Depends(get_embedding_service),
    llm_client = Depends(get_llm_client)
) -> SemanticSearchUseCase:
    """Dependency injection для use case загрузки файла."""
    searcher = HybridSearcher(
        session=session,
        embedding_client=embedding_client,
    )
    expander = ContextExpander(session=session)
    generator = Generator(llm_client=llm_client)

    use_case = SemanticSearchUseCase(
        searcher=searcher,
        expander=expander,
        generator=generator
    )
    return use_case


async def get_hyubrid_search_use_case(
        session: AsyncSession = Depends(get_session),
        embedding_client=Depends(get_embedding_service),
        llm_client=Depends(get_llm_client)
) -> HybridSearchUseCase:
    """Dependency injection для use case загрузки файла."""
    searcher = HybridSearcher(
        session=session,
        embedding_client=embedding_client,
    )
    expander = ContextExpander(session=session)
    generator = Generator(llm_client=llm_client)

    use_case = HybridSearchUseCase(
        searcher=searcher,
        expander=expander,
        generator=generator
    )
    return use_case
