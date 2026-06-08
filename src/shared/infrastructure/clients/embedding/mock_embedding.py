import logging
import random
from src.shared.config.embedding_model_config import embed_model_config

logger = logging.getLogger(__name__)


class MockEmbeddingService:
    """
    Mock сервис для эмбеддингов, который возвращает случайные векторы нужного размера.
    Используется для ускорения отладки без реальных обращений к API.
    """
    
    def __init__(self):
        self.vector_size = embed_model_config.vector_size
        logger.info(f"MockEmbeddingService initialized with vector_size={self.vector_size}")

    async def get_embeddings(self, texts: list[str]) -> list[list[float]]:
        """
        Возвращает mock эмбеддинги для списка текстов.
        Каждый эмбеддинг - вектор размером self.vector_size с случайными значениями.
        """
        if not texts:
            return []

        logger.debug(f"Generating mock embeddings for {len(texts)} texts")
        
        # Генерируем детерминированные эмбеддинги на основе хеша текста
        # чтобы одинаковые тексты всегда имели одинаковые эмбеддинги
        embeddings = []
        for text in texts:
            # Используем хеш текста как seed для воспроизводимости
            seed = hash(text) % (2**31)
            rng = random.Random(seed)
            
            # Генерируем нормализованный вектор
            embedding = [rng.gauss(0, 1) for _ in range(self.vector_size)]
            
            # Нормализуем вектор (опционально, но обычно эмбеддинги нормализованы)
            if embed_model_config.normalize:
                magnitude = sum(x**2 for x in embedding) ** 0.5
                if magnitude > 0:
                    embedding = [x / magnitude for x in embedding]
            
            embeddings.append(embedding)
        
        logger.debug(f"Successfully generated {len(embeddings)} mock embeddings")
        return embeddings

    async def get_embedding(self, text: str) -> list[float]:
        """
        Возвращает mock эмбеддинг для одной строки текста.
        """
        if not text:
            return []

        logger.debug("Generating mock embedding for a single text")
        embeddings = await self.get_embeddings([text])
        return embeddings[0]


# Инстанс mock сервиса для использования в приложении
mock_embedding_service = MockEmbeddingService()
