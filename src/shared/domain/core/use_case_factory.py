"""
Фабрика для создания use cases.
Используется для устранения дублирования кода в API и TG handlers.
"""
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.domain.core.use_cases.documents.create_embeddings import CreateEmbeddingsUseCase, BatchCreateEmbeddingsUseCase
from src.shared.infrastructure.database.repositories.chunk_embedding import ChunkEmbeddingRepository
from src.ingestion.extraction.document_extractor import DocumentExtractor
from src.ingestion.chunking.chunkers import MarkdownHeaderChunker, RecursiveChildSplitter
from src.ingestion.summarization import DocumentSummarizer, ChunkSummarizer, ChunkContextualizer
from src.shared.config.document_processor_config import document_processor_config  # ToDo: убрать
from src.shared.domain.core.use_cases.documents.upload_file import UploadFileUseCase
from src.shared.domain.core.use_cases.documents.create_parent_chunks import (
    CreateParentChunksUseCase,
    BatchCreateParentChunksUseCase,
)
from src.shared.domain.core.use_cases.documents.create_child_chunks import (
    CreateChildChunksUseCase,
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
from src.shared.infrastructure.clients.embedding.embedding import get_embedding_service
from src.shared.infrastructure.clients.llm import get_llm_client
from src.shared.infrastructure.database.repositories.document import DocumentRepository
from src.shared.infrastructure.database.repositories.parent_chunk import ParentChunkRepository
from src.shared.infrastructure.database.repositories.child_chunk import ChildChunkRepository
from src.shared.infrastructure.database.repositories.stream import StreamRepository
from src.shared.infrastructure.database.repositories.stage import StageRepository
from src.shared.infrastructure.database.repositories.project import ProjectRepository


def create_upload_file_use_case(session: AsyncSession) -> UploadFileUseCase:
    """Создает use case для загрузки файла"""
    stream_repository = StreamRepository(session)
    stage_repository = StageRepository(session)
    project_repository = ProjectRepository(session)
    document_repository = DocumentRepository(session)
    document_processor = DocumentExtractor()
    
    return UploadFileUseCase(
        stream_repository=stream_repository,
        stage_repository=stage_repository,
        project_repository=project_repository,
        document_repository=document_repository,
        document_processor=document_processor
    )


def create_create_parent_chunks_use_case(session: AsyncSession) -> CreateParentChunksUseCase:
    """Создает use case для нарезки документа на parent chunks."""
    return CreateParentChunksUseCase(
        document_repository=DocumentRepository(session),
        parent_chunk_repository=ParentChunkRepository(session),
        document_chunker=MarkdownHeaderChunker(document_processor_config),
    )


def create_batch_create_parent_chunks_use_case(session: AsyncSession) -> BatchCreateParentChunksUseCase:
    """Создает use case для batch-нарезки всех EXTRACTED документов."""
    document_repository = DocumentRepository(session)
    return BatchCreateParentChunksUseCase(
        document_repository=document_repository,
        create_parent_chunks=CreateParentChunksUseCase(
            document_repository=document_repository,
            parent_chunk_repository=ParentChunkRepository(session),
            document_chunker=MarkdownHeaderChunker(document_processor_config),
        ),
    )


def create_create_child_chunks_use_case(session: AsyncSession) -> CreateChildChunksUseCase:
    """Создает use case для нарезки parent chunks на child chunks."""
    return CreateChildChunksUseCase(
        document_repository=DocumentRepository(session),
        parent_chunk_repository=ParentChunkRepository(session),
        child_chunk_repository=ChildChunkRepository(session),
        child_splitter=RecursiveChildSplitter(document_processor_config),
    )


def create_batch_create_child_chunks_use_case(session: AsyncSession) -> BatchCreateChildChunksUseCase:
    """Создает use case для batch-нарезки child chunks всех TEXT_PROCESSED документов."""
    document_repository = DocumentRepository(session)
    return BatchCreateChildChunksUseCase(
        document_repository=document_repository,
        create_child_chunks=CreateChildChunksUseCase(
            document_repository=document_repository,
            parent_chunk_repository=ParentChunkRepository(session),
            child_chunk_repository=ChildChunkRepository(session),
            child_splitter=RecursiveChildSplitter(document_processor_config),
        ),
    )


def _create_chunk_summarizer() -> ChunkSummarizer:
    """Собирает ChunkSummarizer с LLM-клиентом."""
    return ChunkSummarizer(client=get_llm_client())


def _create_document_summarizer() -> DocumentSummarizer:
    """Собирает DocumentSummarizer с LLM-клиентом."""
    return DocumentSummarizer(client=get_llm_client())


def create_summarize_document_use_case(session: AsyncSession) -> SummarizeDocumentUseCase:
    """Создает use case для генерации summary документа."""
    return SummarizeDocumentUseCase(
        document_repository=DocumentRepository(session),
        document_summarizer=_create_document_summarizer(),
    )


def create_batch_summarize_documents_use_case(session: AsyncSession) -> BatchSummarizeDocumentsUseCase:
    """Создает use case для batch-генерации summary всех документов без summary."""
    document_repository = DocumentRepository(session)
    return BatchSummarizeDocumentsUseCase(
        document_repository=document_repository,
        summarize_document=SummarizeDocumentUseCase(
            document_repository=document_repository,
            document_summarizer=_create_document_summarizer(),
        ),
    )


def create_summarize_parent_chunks_use_case(session: AsyncSession) -> SummarizeParentChunksUseCase:
    """Создает use case для генерации summary parent chunks документа."""
    return SummarizeParentChunksUseCase(
        document_repository=DocumentRepository(session),
        parent_chunk_repository=ParentChunkRepository(session),
        chunk_summarizer=_create_chunk_summarizer(),
    )


def create_batch_summarize_parent_chunks_use_case(session: AsyncSession) -> BatchSummarizeParentChunksUseCase:
    """Создает use case для batch-генерации summary parent chunks."""
    document_repository = DocumentRepository(session)
    return BatchSummarizeParentChunksUseCase(
        document_repository=document_repository,
        summarize_parent_chunks=SummarizeParentChunksUseCase(
            document_repository=document_repository,
            parent_chunk_repository=ParentChunkRepository(session),
            chunk_summarizer=_create_chunk_summarizer(),
        ),
    )


def _create_chunk_contextualizer() -> ChunkContextualizer:
    """Собирает ChunkContextualizer с LLM-клиентом."""
    return ChunkContextualizer(client=get_llm_client())


def create_contextualize_child_chunks_use_case(session: AsyncSession) -> ContextualizeChildChunksUseCase:
    """Создает use case для контекстуализации child chunks документа."""
    return ContextualizeChildChunksUseCase(
        document_repository=DocumentRepository(session),
        parent_chunk_repository=ParentChunkRepository(session),
        child_chunk_repository=ChildChunkRepository(session),
        chunk_contextualizer=_create_chunk_contextualizer(),
    )


def create_batch_contextualize_child_chunks_use_case(session: AsyncSession) -> BatchContextualizeChildChunksUseCase:
    """Создает use case для batch-контекстуализации child chunks всех подходящих документов."""
    document_repository = DocumentRepository(session)
    return BatchContextualizeChildChunksUseCase(
        document_repository=document_repository,
        contextualize_child_chunks=ContextualizeChildChunksUseCase(
            document_repository=document_repository,
            parent_chunk_repository=ParentChunkRepository(session),
            child_chunk_repository=ChildChunkRepository(session),
            chunk_contextualizer=_create_chunk_contextualizer(),
        ),
    )


def create_batch_create_embeddings_use_case(session: AsyncSession) -> BatchCreateEmbeddingsUseCase:
    document_repository = DocumentRepository(session)
    create_embeddings_use_case = CreateEmbeddingsUseCase(
        document_repository=document_repository,
        parent_chunk_repository=ParentChunkRepository(session),
        child_chunk_repository=ChildChunkRepository(session),
        embedding_repository=ChunkEmbeddingRepository(session),
        embedding_service=get_embedding_service(),
        batch_size=100,
    )
    return BatchCreateEmbeddingsUseCase(
        document_repository=document_repository,
        create_embeddings_use_case=create_embeddings_use_case,
    )