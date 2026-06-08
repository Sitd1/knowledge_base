import json
import logging
from typing import Optional, Any, List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.domain.core.dependencies.ingestion import (
    get_upload_file_use_case,
    get_create_parent_chunks_use_case,
    get_batch_create_parent_chunks_use_case,
    get_batch_create_child_chunks_use_case,
    get_summarize_document_use_case,
    get_batch_summarize_documents_use_case,
    get_summarize_parent_chunks_use_case,
    get_batch_summarize_parent_chunks_use_case,
    get_contextualize_child_chunks_use_case,
    get_batch_contextualize_child_chunks_use_case,
    get_create_batch_create_embeddings_use_case
)
from src.shared.domain.core.use_cases.documents.create_embeddings import BatchCreateEmbeddingsOutput, BatchCreateEmbeddingsUseCase
from src.shared.domain.core.use_cases.documents.upload_file import (
    UploadFileUseCase,
    UploadFileInput,
    UploadFileOutput,
)
from src.shared.domain.core.use_cases.documents.create_parent_chunks import (
    CreateParentChunksUseCase,
    CreateParentChunksInput,
    CreateParentChunksOutput,
    BatchCreateParentChunksUseCase,
    BatchCreateParentChunksOutput,
)
from src.shared.domain.core.use_cases.documents.create_child_chunks import (
    BatchCreateChildChunksUseCase,
    BatchCreateChildChunksOutput,
)
from src.shared.domain.core.use_cases.documents.summarize_document import (
    SummarizeDocumentUseCase,
    SummarizeDocumentInput,
    SummarizeDocumentOutput,
    BatchSummarizeDocumentsUseCase,
    BatchSummarizeDocumentsOutput,
)
from src.shared.domain.core.use_cases.documents.summarize_parent_chunks import (
    SummarizeParentChunksUseCase,
    SummarizeParentChunksInput,
    SummarizeParentChunksOutput,
    BatchSummarizeParentChunksUseCase,
    BatchSummarizeParentChunksOutput,
)
from src.shared.domain.core.use_cases.documents.contextualize_child_chunks import (
    ContextualizeChildChunksUseCase,
    ContextualizeChildChunksInput,
    ContextualizeChildChunksOutput,
    BatchContextualizeChildChunksUseCase,
    BatchContextualizeChildChunksOutput,
)
from src.api.schemas.ingestion import DocumentResponse
from src.shared.infrastructure.database.async_connection.session import get_session
from src.shared.infrastructure.database.repositories.document import DocumentRepository

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ingestion", tags=["ingestion"])



async def parse_metadata(meta_info: str | None) -> dict[str, Any]:
    # 1. Если метаданные не переданы, возвращаем пустой словарь
    if not meta_info:
        return {}

    try:
        # 2. Пытаемся распарсить строку
        metadata = json.loads(meta_info)

        # Проверка, что на выходе именно объект (dict), а не число или строка
        if not isinstance(metadata, dict):
            raise ValueError("Metadata must be a JSON object")

        logger.debug(f"Parsed metadata: {metadata}")
        return metadata

    except (json.JSONDecodeError, ValueError) as e:
        logger.warning(f"Invalid JSON in meta_info: {meta_info} | Error: {e}")
        raise HTTPException(
            status_code=400,
            detail="meta_info должен быть валидной JSON-строкой (объектом)"
        )


@router.post("/upload", response_model=UploadFileOutput)
async def upload_document(
    file: UploadFile = File(...),
    stream_name: str = Form(...),
    stage_name: Optional[str] = Form(None),
    project_name: Optional[str] = Form(None),
    meta_info: Optional[str] = Form(None),
    upload_file_use_case: UploadFileUseCase = Depends(get_upload_file_use_case)
):
    """
    Эндпоинт для загрузки файла документа. 
    Извлекает текст, разбивает на чанки, создает эмбеддинги и сохраняет в БД.
    
    - stream_name: обязательный, должен существовать
    - stage_name: опциональный, если указан — должен существовать в stream
    - project_name: опциональный, требует наличия stage
    """
    logger.info(f"Uploading document: {file.filename}, stream: {stream_name}, stage: {stage_name}")
    try:
        # Парсим метаданные
        metadata = await parse_metadata(meta_info)

        # Читаем содержимое файла
        file_content = await file.read()

        # Формируем input для use case
        input_data = UploadFileInput(
            file_name=file.filename,
            file_content=file_content,
            stream_name=stream_name,
            stage_name=stage_name,
            project_name=project_name,
            meta_info=metadata
        )

        # Выполняем use case
        result = await upload_file_use_case.execute(input_data)
        
        if result.is_duplicate:
            logger.info(f"Document was a duplicate, returned existing ID: {result.document_id}")
        else:
            logger.info(f"Successfully processed and stored document: {file.filename}")
        
        return result
    except HTTPException:
        raise
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error uploading document {file.filename}: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/chunks", response_model=BatchCreateParentChunksOutput)
async def batch_create_parent_chunks(
    use_case: BatchCreateParentChunksUseCase = Depends(get_batch_create_parent_chunks_use_case),
):
    """Создать parent chunks для всех документов в статусе EXTRACTED."""
    try:
        result = await use_case.execute()
        logger.info(
            "Batch chunking: %d found, %d ok, %d failed",
            result.total_found, result.successful, result.failed,
        )
        return result
    except Exception as e:
        logger.error("Error in batch chunking: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/child-chunks", response_model=BatchCreateChildChunksOutput)
async def batch_create_child_chunks(
    use_case: BatchCreateChildChunksUseCase = Depends(get_batch_create_child_chunks_use_case),
):
    """Создать child chunks для всех документов в статусе TEXT_PROCESSED."""
    try:
        result = await use_case.execute()
        logger.info(
            "Batch child chunking: %d found, %d ok, %d failed",
            result.total_found, result.successful, result.failed,
        )
        return result
    except Exception as e:
        logger.error("Error in batch child chunking: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/summarize", response_model=BatchSummarizeDocumentsOutput)
async def batch_summarize_documents(
    use_case: BatchSummarizeDocumentsUseCase = Depends(get_batch_summarize_documents_use_case),
):
    """Сгенерировать summary для всех документов без summary."""
    try:
        result = await use_case.execute()
        logger.info(
            "Batch summarization: %d found, %d ok, %d failed",
            result.total_found, result.successful, result.failed,
        )
        return result
    except Exception as e:
        logger.error("Error in batch summarization: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/parent-chunks/summarize", response_model=BatchSummarizeParentChunksOutput)
async def batch_summarize_parent_chunks(
    use_case: BatchSummarizeParentChunksUseCase = Depends(get_batch_summarize_parent_chunks_use_case),
):
    """Сгенерировать summary для parent chunks всех подходящих документов."""
    try:
        result = await use_case.execute()
        logger.info(
            "Batch parent chunk summarization: %d found, %d ok, %d failed",
            result.total_found, result.successful, result.failed,
        )
        return result
    except Exception as e:
        logger.error("Error in batch parent chunk summarization: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/{document_id}/chunks", response_model=CreateParentChunksOutput)
async def create_parent_chunks(
    document_id: int,
    use_case: CreateParentChunksUseCase = Depends(get_create_parent_chunks_use_case),
):
    """Создать parent chunks для документа в статусе EXTRACTED."""
    try:
        result = await use_case.execute(CreateParentChunksInput(document_id=document_id)) # ToDo нужно будет сделать пачкой
        logger.info("Created %d parent chunks for document %d", result.parent_chunks_created, document_id)
        return result
    except ValueError as e:
        logger.warning("Validation error for document %d: %s", document_id, e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error creating chunks for document %d: %s", document_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/{document_id}/summarize", response_model=SummarizeDocumentOutput)
async def summarize_document(
    document_id: int,
    use_case: SummarizeDocumentUseCase = Depends(get_summarize_document_use_case),
):
    """Сгенерировать summary для документа через LLM."""
    try:
        result = await use_case.execute(SummarizeDocumentInput(document_id=document_id))
        logger.info("Document %d summarized", document_id)
        return result
    except ValueError as e:
        logger.warning("Validation error for document %d: %s", document_id, e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error summarizing document %d: %s", document_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/{document_id}/parent-chunks/summarize", response_model=SummarizeParentChunksOutput)
async def summarize_parent_chunks(
    document_id: int,
    use_case: SummarizeParentChunksUseCase = Depends(get_summarize_parent_chunks_use_case),
):
    """Сгенерировать summary для parent chunks документа через LLM."""
    try:
        result = await use_case.execute(SummarizeParentChunksInput(document_id=document_id))
        logger.info(
            "Document %d: %d parent chunks summarized, %d skipped",
            document_id, result.chunks_summarized, result.chunks_skipped,
        )
        return result
    except ValueError as e:
        logger.warning("Validation error for document %d: %s", document_id, e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error summarizing parent chunks for document %d: %s", document_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/child-chunks/contextualize", response_model=BatchContextualizeChildChunksOutput)
async def batch_contextualize_child_chunks(
    use_case: BatchContextualizeChildChunksUseCase = Depends(get_batch_contextualize_child_chunks_use_case),
):
    """Сгенерировать context для child chunks всех подходящих документов."""
    try:
        result = await use_case.execute()
        logger.info(
            "Batch child chunk contextualization: %d found, %d ok, %d failed",
            result.total_found, result.successful, result.failed,
        )
        return result
    except Exception as e:
        logger.error("Error in batch child chunk contextualization: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/documents/{document_id}/child-chunks/contextualize", response_model=ContextualizeChildChunksOutput)
async def contextualize_child_chunks(
    document_id: int,
    use_case: ContextualizeChildChunksUseCase = Depends(get_contextualize_child_chunks_use_case),
):
    """Сгенерировать context для child chunks документа через LLM."""
    try:
        result = await use_case.execute(ContextualizeChildChunksInput(document_id=document_id))
        logger.info(
            "Document %d: %d child chunks contextualized, %d skipped",
            document_id, result.chunks_contextualized, result.chunks_skipped,
        )
        return result
    except ValueError as e:
        logger.warning("Validation error for document %d: %s", document_id, e)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Error contextualizing child chunks for document %d: %s", document_id, e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/documents", response_model=List[DocumentResponse])
async def get_documents(session: AsyncSession = Depends(get_session)):
    """Получить список всех документов."""
    repo = DocumentRepository(session)
    documents = await repo.get_all()
    logger.info(f"Retrieved {len(documents)} documents")
    return documents


@router.delete("/documents/{document_id}", status_code=204)
async def delete_document(
    document_id: int,
    session: AsyncSession = Depends(get_session)
):
    """
    Удалить документ и все связанные с ним chunks и embeddings.
    Каскадное удаление настроено на уровне БД.
    """
    repo = DocumentRepository(session)
    
    document = await repo.get(document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    logger.info(f"Deleting document: {document.file_name} (ID: {document_id})")
    await repo.delete(document)
    await session.commit()
    logger.info(f"Document {document_id} deleted successfully")


@router.post("/documents/embeddings/batch", response_model=BatchCreateEmbeddingsOutput)
async def batch_create_embeddings(
    use_case: BatchCreateEmbeddingsUseCase = Depends(get_create_batch_create_embeddings_use_case),
):
    """Создать эмбеддинги для всех документов без эмбеддингов."""
    try:
        result = await use_case.execute()
        logger.info(
            "Batch create embeddings: %d total, %d succeeded, %d failed",
            result.total, result.succeeded, result.failed,
        )
        return result
    except Exception as e:
        logger.error("Error in batch create embeddings: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
