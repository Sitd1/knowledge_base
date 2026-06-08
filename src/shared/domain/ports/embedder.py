"""Порт эмбеддера. Используется и ingestion (чанки), и retrieve (запросы)."""

from typing import Protocol


class Embedder(Protocol):
    """Эмбеддер с разделением document/query input_type.

    Атрибуты model и dim нужны use case'ам, чтобы сохранить их в Embedding сущность
    и сверять с Collection.embedding_model.
    """

    model: str
    dim: int

    async def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
    async def embed_query(self, text: str) -> list[float]: ...
