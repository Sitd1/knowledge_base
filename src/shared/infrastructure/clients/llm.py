from langchain_openai import ChatOpenAI
from src.shared.config.llm_config import llm_config


def get_llm_client() -> ChatOpenAI:
    """Создаёт настроенный LLM-клиент из конфигурации."""
    return ChatOpenAI(
        model=llm_config.model,
        api_key=llm_config.api_key,
        base_url=llm_config.base_url,
        temperature=llm_config.temperature,
        max_retries=llm_config.max_retries,
        timeout=llm_config.timeout_seconds,
    )

if __name__ == "__main__":
    llm = get_llm_client()
    response = llm.invoke('А Ты кто, Воин?')
    print(response.content)
