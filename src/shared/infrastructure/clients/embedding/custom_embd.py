import logging
import httpx
import os
import math
from src.shared.config.embedding_model_config import embed_model_config

logger = logging.getLogger(__name__)


class EmbeddingService:
    def __init__(self):
        self.base_url = embed_model_config.base_url.rstrip("/")
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=60.0)

    async def get_embeddings(self, texts: list[str]) -> list[list[float]]:
        """
        Получает эмбеддинги для списка текстов через удаленный сервис.
        В целях экономии ресурсов сервиса тексты обрабатываются батчами.
        """
        if not texts:
            return []

        logger.debug(f"Requesting embeddings for {len(texts)} texts in batches")
        all_embeddings = []
        batch_size = embed_model_config.batch_size

        total_batch_count = math.ceil(len(texts) / batch_size)

        try:
            for i in range(0, len(texts), batch_size):
                batch = texts[i: i + batch_size]
                logger.debug(f"Processing batch {i // batch_size + 1} / {total_batch_count} (size: {len(batch)})")
                response = await self.client.post(
                    "/v1/embeddings",
                    json={"input": batch}
                )
                response.raise_for_status()
                data = response.json()
                all_embeddings.extend(data["data"])

            logger.debug(f"Successfully received {len(all_embeddings)} embeddings total")
            return all_embeddings
        except Exception as e:
            logger.error(f"Error getting embeddings: {str(e)} from {self.base_url}")
            raise

    async def get_embedding(self, text: str) -> list[float]:
        """
        Получает эмбеддинг для одной строки текста через удаленный сервис.
        """
        if not text:
            return []

        logger.debug("Requesting embedding for a single text")
        try:
            response = await self.client.post(
                "/v1/embeddings",
                json={
                    "input": text,
                    "model": embed_model_config.model
                }
            )
            response.raise_for_status()
            data = response.json()
            logger.debug("Successfully received single embedding")
            # API возвращает список эмбеддингов, даже если на вход пришла одна строка
            # (в реализации выше: texts = [request.input] if isinstance(request.input, str) else request.input)
            return data["data"][0]
        except Exception as e:
            logger.error(f"Error getting single embedding: {str(e)} from {self.base_url}")
            raise


def get_embedding_service():
    """
    Фабричная функция для получения сервиса эмбеддингов.
    Если установлена переменная окружения USE_MOCK_EMBEDDING=true,
    возвращает mock сервис для ускорения отладки.
    """
    use_mock = os.getenv("USE_MOCK_EMBEDDING", "false").lower() in ("true", "1", "yes")

    if use_mock:
        logger.debug("Using MockEmbeddingService for faster debugging")
        from src.shared.infrastructure.clients.embedding.mock_embedding import MockEmbeddingService
        return MockEmbeddingService()
    else:
        logger.debug("Using real EmbeddingService")
        return EmbeddingService()
