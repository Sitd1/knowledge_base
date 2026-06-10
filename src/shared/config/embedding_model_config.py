from dotenv import load_dotenv
from pydantic import SecretStr, field_validator
from pydantic_settings import SettingsConfigDict

from src.shared.config.base import ConfigBase, strip_wrapping_quotes

load_dotenv()

# Должно совпадать с Vector(dim) в chunk_embeddings (pgvector)
EMBEDDING_DIM = 2048


class EmbeddingModelConfig(ConfigBase):
    model_config = SettingsConfigDict(env_prefix="EMBED_")
    model: str
    api_key: SecretStr
    base_url: str
    dimensions: int = EMBEDDING_DIM

    batch_size: int = 64  # в langchain это называется chunk_size
    max_retries: int = 5
    timeout_seconds: float = 60.0


embed_model_config = EmbeddingModelConfig()


if __name__ == "__main__":
    print(embed_model_config)
