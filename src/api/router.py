from fastapi import APIRouter
from src.api.v1 import ingestion, streams, retrieve

api_router = APIRouter()

api_router.include_router(retrieve.router, prefix="/v1")
api_router.include_router(ingestion.router, prefix="/v1")
api_router.include_router(streams.router, prefix="/v1")
