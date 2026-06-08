from langchain_openai import OpenAIEmbeddings


# Импортируйте ваш конфиг здесь
from src.shared.config.embedding_model_config import embed_model_config

def get_embedding_service() -> OpenAIEmbeddings:
    """Создаёт настроенный клиент для эмбеддингов из конфигурации.
    Методы:
        embed_query(text) — для получения вектора одной строки.
        embed_documents([text1, text2]) — для пакетной обработки списка текстов.
    """
    return OpenAIEmbeddings(
        model=embed_model_config.model,
        # Извлекаем строку из SecretStr
        api_key=embed_model_config.api_key,
        base_url=embed_model_config.base_url,
        chunk_size=embed_model_config.chunk_size,
        # В OpenAIEmbeddings параметры таймаута и ретраев передаются так:
        max_retries=embed_model_config.max_retries,
        request_timeout=embed_model_config.timeout_seconds,
        dimensions=embed_model_config.dimensions,
        # Формат кодирования (обычно 'float')
        # embedding_ctx_length=None,  # Можно ограничить, если нужно
    )


if __name__ == "__main__":
    embed_model = get_embedding_service()

    # Пример создания эмбеддинга для одной строки
    text = "Что ты, Воин?"
    # vector = embed_model.embed_query(text)
    # print(f"Длина вектора: {len(vector)}")
    # print(f"Первые 5 значений: {vector[:5]}")
    vectors = embed_model.embed_documents([text, text])
    print(len(vectors))
    print(len(vectors[0]))
    print(vectors[0][:5])
