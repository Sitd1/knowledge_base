from dotenv import load_dotenv
from pydantic import field_validator, model_validator
from pydantic_settings import SettingsConfigDict

from src.shared.config.base import ConfigBase


load_dotenv()


class DocumentParserConfig(ConfigBase):
    """
    Configuration for external document parser (Docling-compatible API).
    """

    model_config = SettingsConfigDict(env_prefix="DOCUMENT_PARSER_")

    local: bool = True
    url: str = ""
    endpoint: str = "v1/convert/file"
    timeout_seconds: float = 60.0
    connect_timeout_seconds: float = 10.0
    read_timeout_seconds: float = 60.0
    write_timeout_seconds: float = 60.0
    pool_timeout_seconds: float = 10.0
    max_retries: int = 2
    retry_base_delay_seconds: float = 0.5
    retry_max_delay_seconds: float = 5.0
    retry_jitter_seconds: float = 0.2
    fallback_to_local: bool = False
    enabled_extensions: tuple[str, ...] = (".pdf", ".docx", ".pptx")

    @field_validator("enabled_extensions", mode="before")
    @classmethod
    def _parse_enabled_extensions(cls, value):
        """
        Allows comma-separated env value, e.g. ".pdf,.docx,.pptx".
        """
        if isinstance(value, str):
            parts = [item.strip().lower() for item in value.split(",")]
            return tuple(item if item.startswith(".") else f".{item}" for item in parts if item)
        return value

    @field_validator("endpoint", mode="before")
    @classmethod
    def _normalize_endpoint(cls, value: str) -> str:
        return str(value).strip().lstrip("/")

    @model_validator(mode="after")
    def _validate_remote_settings(self):
        if not self.local and not self.url.strip():
            raise ValueError("DOCUMENT_PARSER_URL must be set when DOCUMENT_PARSER_LOCAL=false")
        if self.timeout_seconds <= 0:
            raise ValueError("DOCUMENT_PARSER_TIMEOUT_SECONDS must be > 0")
        if self.connect_timeout_seconds <= 0:
            raise ValueError("DOCUMENT_PARSER_CONNECT_TIMEOUT_SECONDS must be > 0")
        if self.read_timeout_seconds <= 0:
            raise ValueError("DOCUMENT_PARSER_READ_TIMEOUT_SECONDS must be > 0")
        if self.write_timeout_seconds <= 0:
            raise ValueError("DOCUMENT_PARSER_WRITE_TIMEOUT_SECONDS must be > 0")
        if self.pool_timeout_seconds <= 0:
            raise ValueError("DOCUMENT_PARSER_POOL_TIMEOUT_SECONDS must be > 0")
        if self.max_retries < 0:
            raise ValueError("DOCUMENT_PARSER_MAX_RETRIES must be >= 0")
        if self.retry_base_delay_seconds < 0:
            raise ValueError("DOCUMENT_PARSER_RETRY_BASE_DELAY_SECONDS must be >= 0")
        if self.retry_max_delay_seconds < 0:
            raise ValueError("DOCUMENT_PARSER_RETRY_MAX_DELAY_SECONDS must be >= 0")
        if self.retry_jitter_seconds < 0:
            raise ValueError("DOCUMENT_PARSER_RETRY_JITTER_SECONDS must be >= 0")

        # Backward compatibility: if explicit per-phase timeout envs are absent,
        # continue using DOCUMENT_PARSER_TIMEOUT_SECONDS for read/write.
        if self.read_timeout_seconds == 60.0 and self.timeout_seconds != 60.0:
            self.read_timeout_seconds = self.timeout_seconds
        if self.write_timeout_seconds == 60.0 and self.timeout_seconds != 60.0:
            self.write_timeout_seconds = self.timeout_seconds
        return self


document_parser_config = DocumentParserConfig()


if __name__ == "__main__":
    print(document_parser_config)
