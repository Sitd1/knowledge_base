from langchain_openai import OpenAIEmbeddings
from openai import OpenAIError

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
        api_key=embed_model_config.api_key,
        base_url=embed_model_config.base_url,
        dimensions=embed_model_config.dimensions,
        chunk_size=embed_model_config.batch_size,
        max_retries=embed_model_config.max_retries,
        timeout=embed_model_config.timeout_seconds,
    )


if __name__ == "__main__":
    embed_model = get_embedding_service()

    # Пример создания эмбеддинга для одной строки
    text = "Что ты, Воин?"
    # vector = embed_model.embed_query(text)
    # print(f"Длина вектора: {len(vector)}")
    # print(f"Первые 5 значений: {vector[:5]}")

    vectors = None
    for i in range(5):
        try:
            vectors = embed_model.embed_documents([text, text])
            if vectors is not None:
                break
        except OpenAIError as e:
            print(e)
            print(i + 1)

    print(len(vectors))
    print(len(vectors[0]))
    print(vectors[0][:5])
