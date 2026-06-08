from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.domain.core.use_cases.documents.upload_file import UploadFileUseCase
from src.shared.domain.core.use_cases.documents.create_parent_chunks import (
    CreateParentChunksUseCase,
    BatchCreateParentChunksUseCase,
)
from src.shared.domain.core.use_cases.documents.create_child_chunks import (
    BatchCreateChildChunksUseCase,
)
from src.shared.domain.core.use_cases.documents.summarize_document import (
    SummarizeDocumentUseCase,
    BatchSummarizeDocumentsUseCase,
)
from src.shared.domain.core.use_cases.documents.summarize_parent_chunks import (
    SummarizeParentChunksUseCase,
    BatchSummarizeParentChunksUseCase,
)
from src.shared.domain.core.use_cases.documents.contextualize_child_chunks import (
    ContextualizeChildChunksUseCase,
    BatchContextualizeChildChunksUseCase,
)

from src.shared.domain.core.use_cases.documents.create_embeddings import BatchCreateEmbeddingsUseCase
from src.shared.domain.core.use_case_factory import (
    create_upload_file_use_case,
    create_create_parent_chunks_use_case,
    create_batch_create_parent_chunks_use_case,
    create_batch_create_child_chunks_use_case,
    create_summarize_document_use_case,
    create_batch_summarize_documents_use_case,
    create_summarize_parent_chunks_use_case,
    create_batch_summarize_parent_chunks_use_case,
    create_contextualize_child_chunks_use_case,
    create_batch_contextualize_child_chunks_use_case,
    create_batch_create_embeddings_use_case
)
from src.shared.infrastructure.database.async_connection.session import get_session


async def get_upload_file_use_case(
    session: AsyncSession = Depends(get_session)
) -> UploadFileUseCase:
    """Dependency injection для use case загрузки файла."""
    return create_upload_file_use_case(session)


async def get_create_parent_chunks_use_case(
    session: AsyncSession = Depends(get_session)
) -> CreateParentChunksUseCase:
    """Dependency injection для use case создания parent chunks."""
    return create_create_parent_chunks_use_case(session)


async def get_batch_create_parent_chunks_use_case(
    session: AsyncSession = Depends(get_session)
) -> BatchCreateParentChunksUseCase:
    """Dependency injection для batch use case создания parent chunks."""
    return create_batch_create_parent_chunks_use_case(session)


async def get_batch_create_child_chunks_use_case(
    session: AsyncSession = Depends(get_session)
) -> BatchCreateChildChunksUseCase:
    """Dependency injection для batch use case создания child chunks."""
    return create_batch_create_child_chunks_use_case(session)


async def get_summarize_document_use_case(
    session: AsyncSession = Depends(get_session)
) -> SummarizeDocumentUseCase:
    """Dependency injection для use case генерации summary документа."""
    return create_summarize_document_use_case(session)


async def get_batch_summarize_documents_use_case(
    session: AsyncSession = Depends(get_session)
) -> BatchSummarizeDocumentsUseCase:
    """Dependency injection для batch use case генерации summary."""
    return create_batch_summarize_documents_use_case(session)


async def get_summarize_parent_chunks_use_case(
    session: AsyncSession = Depends(get_session)
) -> SummarizeParentChunksUseCase:
    """Dependency injection для use case генерации summary parent chunks."""
    return create_summarize_parent_chunks_use_case(session)


async def get_batch_summarize_parent_chunks_use_case(
    session: AsyncSession = Depends(get_session)
) -> BatchSummarizeParentChunksUseCase:
    """Dependency injection для batch use case генерации summary parent chunks."""
    return create_batch_summarize_parent_chunks_use_case(session)


async def get_contextualize_child_chunks_use_case(
    session: AsyncSession = Depends(get_session)
) -> ContextualizeChildChunksUseCase:
    """Dependency injection для use case контекстуализации child chunks."""
    return create_contextualize_child_chunks_use_case(session)


async def get_batch_contextualize_child_chunks_use_case(
    session: AsyncSession = Depends(get_session)
) -> BatchContextualizeChildChunksUseCase:
    """Dependency injection для batch use case контекстуализации child chunks."""
    return create_batch_contextualize_child_chunks_use_case(session)

async def get_create_batch_create_embeddings_use_case(
    session: AsyncSession = Depends(get_session)
) -> BatchCreateEmbeddingsUseCase:
    """Dependency injection для batch use case create embeddings."""
    return create_batch_create_embeddings_use_case(session)
