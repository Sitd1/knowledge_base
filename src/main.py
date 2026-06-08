"""FastAPI-приложение: точка входа."""

from fastapi import FastAPI

from src.ingestion.api.routers import collections as collections_router
from src.ingestion.api.routers import documents as documents_router

app = FastAPI(title="RAG")

app.include_router(collections_router.router, prefix="/api/v1/ingestion")
app.include_router(documents_router.router, prefix="/api/v1/ingestion")
