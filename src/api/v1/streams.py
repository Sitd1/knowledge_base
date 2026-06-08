import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.shared.infrastructure.database.async_connection.session import get_session
from src.shared.infrastructure.database.repositories.stream import StreamRepository
from src.shared.infrastructure.database.repositories.stage import StageRepository
from src.api.schemas.ingestion import (
    StreamCreate, StreamResponse,
    StageCreate, StageResponse, StageWithStreamResponse
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/streams", tags=["streams"])


# --- Stream endpoints ---

@router.get("", response_model=List[StreamResponse])
async def get_streams(session: AsyncSession = Depends(get_session)):
    """Получить список всех streams."""
    repo = StreamRepository(session)
    return await repo.get_all()


@router.post("", response_model=StreamResponse, status_code=201)
async def create_stream(
    data: StreamCreate,
    session: AsyncSession = Depends(get_session)
):
    """Создать новый stream."""
    repo = StreamRepository(session)
    
    existing = await repo.get_by_name(data.stream_name)
    if existing:
        raise HTTPException(
            status_code=400, 
            detail=f"Stream '{data.stream_name}' already exists"
        )
    
    stream = await repo.create(data.stream_name)
    await session.commit()
    return stream


@router.delete("/{stream_id}", status_code=204)
async def delete_stream(
    stream_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Удалить stream и все связанные stages."""
    repo = StreamRepository(session)
    
    stream = await repo.get(stream_id)
    if not stream:
        raise HTTPException(status_code=404, detail="Stream not found")
    
    await repo.delete(stream)
    await session.commit()


# --- Stage endpoints ---

@router.get("/all-stages", response_model=List[StageWithStreamResponse])
async def get_all_stages(session: AsyncSession = Depends(get_session)):
    """Получить список всех stages с привязкой к streams."""
    repo = StageRepository(session)
    return await repo.get_all()


@router.get("/{stream_id}/stages", response_model=List[StageResponse])
async def get_stages(
    stream_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Получить список stages для stream."""
    stream_repo = StreamRepository(session)
    stage_repo = StageRepository(session)
    
    stream = await stream_repo.get(stream_id)
    if not stream:
        raise HTTPException(status_code=404, detail="Stream not found")
    
    return await stage_repo.get_all_by_stream(stream_id)


@router.post("/{stream_id}/stages", response_model=StageResponse, status_code=201)
async def create_stage(
    stream_id: int,
    data: StageCreate,
    session: AsyncSession = Depends(get_session)
):
    """Создать новый stage в stream."""
    stream_repo = StreamRepository(session)
    stage_repo = StageRepository(session)
    
    stream = await stream_repo.get(stream_id)
    if not stream:
        raise HTTPException(status_code=404, detail="Stream not found")
    
    existing = await stage_repo.get_by_name(stream_id, data.stage_name)
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Stage '{data.stage_name}' already exists in this stream"
        )
    
    stage = await stage_repo.create(stream_id, data.stage_name)
    await session.commit()
    return stage


@router.delete("/{stream_id}/stages/{stage_id}", status_code=204)
async def delete_stage(
    stream_id: int,
    stage_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Удалить stage. Не удалится если есть связанные документы."""
    stream_repo = StreamRepository(session)
    stage_repo = StageRepository(session)
    
    stream = await stream_repo.get(stream_id)
    if not stream:
        raise HTTPException(status_code=404, detail="Stream not found")
    
    stage = await stage_repo.get(stage_id)
    if not stage or stage.stream_id != stream_id:
        raise HTTPException(
            status_code=404, 
            detail="Stage not found in this stream"
        )
    
    try:
        await stage_repo.delete(stage)
        await session.commit()
    except Exception as e:
        logger.warning(f"Cannot delete stage {stage_id}: {e}")
        raise HTTPException(
            status_code=400,
            detail="Cannot delete stage with linked documents"
        )
