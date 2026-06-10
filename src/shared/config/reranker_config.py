from dotenv import load_dotenv
from pydantic import SecretStr
from pydantic_settings import SettingsConfigDict

from src.shared.config.base import ConfigBase


load_dotenv()

class RerankerConfig(ConfigBase):
    model_config = SettingsConfigDict(env_prefix="RERANKER_")
    api_key: SecretStr
    model: str
    base_url: str
    top_n: int
    timeout: float = 60


reranker_config = RerankerConfig()

if __name__ == "__main__":
    print(reranker_config)
