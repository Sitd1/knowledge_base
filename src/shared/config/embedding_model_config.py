from dotenv import load_dotenv
from pydantic import SecretStr
from pydantic_settings import SettingsConfigDict

from src.shared.config.base import ConfigBase

load_dotenv()


# class CustomEmbedConfigBase(ConfigBase):
#     model_config = SettingsConfigDict(env_prefix="EMBED_")
#     model: str
#     vector_size: int
#     hf_hub_offline: str
#     device: str
#     local_files_only: bool
#     normalize: bool
#     base_url: str = "http://host.docker.internal:8002"
#     batch_size: int = 4

class EmbedConfigBase(ConfigBase):
    model_config = SettingsConfigDict(env_prefix="EMBED_")
    api_key: SecretStr
    model: str
    base_url: str | None = None
    dimensions: int = 1536
    chunk_size: int = 100
    encoding_format: str | None = "float"
    max_retries: int = 2
    temperature: float = 0.1
    timeout_seconds: float = 300.0

    retry_max_attempts: int = 5
    retry_min_wait_seconds: float = 1.0
    retry_max_wait_seconds: float = 60.0
    retry_jitter_seconds: float = 1.0

    batch_delay_seconds: float = 1.0


    # api_key: SecretStr = llm_config.api_key
    # base_url: str = llm_config.base_url

embed_model_config = EmbedConfigBase()

if __name__ == "__main__":
    print(embed_model_config)
