"""HTTP-роутер для документов."""

from uuid import UUID

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from src.ingestion.api.deps import RegisterDocumentDep
from src.ingestion.api.schemas import DocumentResponse
from src.ingestion.application.register_document import RegisterDocumentInput
from src.shared.domain.exceptions import CollectionNotFound, DocumentAlreadyExists

router = APIRouter(prefix="/collections/{collection_id}/documents", tags=["documents"])


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_document(
    collection_id: UUID,
    use_case: RegisterDocumentDep,
    file: UploadFile = File(...),
) -> DocumentResponse:
    content = await file.read()
    try:
        document = await use_case.execute(
            RegisterDocumentInput(
                collection_id=collection_id,
                filename=file.filename or "unnamed",
                content=content,
            )
        )
    except CollectionNotFound as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except DocumentAlreadyExists as e:
        raise HTTPException(status_code=409, detail=str(e)) from e

    return DocumentResponse(
        id=document.id,
        collection_id=document.collection_id,
        filename=document.filename,
        content_hash=document.content_hash,
        status=document.status.value,
        created_at=document.created_at,
    )
