from dotenv import load_dotenv
from pydantic_settings import SettingsConfigDict
from pydantic import SecretStr

from src.shared.config.base import ConfigBase


load_dotenv()


# LLM Agent
class BaseLLMConfig(ConfigBase):
    model_config = SettingsConfigDict(env_prefix="LLM_")

    api_key: SecretStr
    model: str
    base_url: str | None = None
    max_retries: int = 2
    temperature: float = 0.1
    timeout_seconds: float = 300.0

    retry_max_attempts: int = 5
    retry_min_wait_seconds: float = 1.0
    retry_max_wait_seconds: float = 60.0
    retry_jitter_seconds: float = 1.0

    batch_delay_seconds: float = 1.0



llm_config = BaseLLMConfig()

if __name__ == "__main__":
    print(llm_config)
