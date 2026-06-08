"""HTTP-роутер для управления коллекциями."""

from fastapi import APIRouter, HTTPException, status

from src.ingestion.api.deps import CreateCollectionDep
from src.ingestion.api.schemas import CollectionResponse, CreateCollectionRequest
from src.ingestion.application.create_collection import CreateCollectionInput
from src.shared.domain.exceptions import CollectionAlreadyExists

router = APIRouter(prefix="/collections", tags=["collections"])


@router.post(
    "",
    response_model=CollectionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_collection(
    body: CreateCollectionRequest,
    use_case: CreateCollectionDep,
) -> CollectionResponse:
    try:
        collection = await use_case.execute(
            CreateCollectionInput(
                name=body.name,
                embedding_model=body.embedding_model,
            )
        )
    except CollectionAlreadyExists as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        ) from e

    return CollectionResponse(
        id=collection.id,
        name=collection.name,
        embedding_model=collection.embedding_model,
        created_at=collection.created_at,
    )
