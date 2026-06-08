import logging

from src.shared.config.document_parser_config import document_parser_config
from src.shared.infrastructure.clients.document_parser import (
    DocumentParserClient,
    DocumentParserClientError,
)
from src.ingestion.extraction.parsers.base import BaseParser
from src.ingestion.extraction.text_cleaner import clean_markdown

logger = logging.getLogger(__name__)


class DoclingRemoteParser(BaseParser):
    """
    Parser adapter that delegates file conversion to remote Docling service.
    """

    def __init__(self, client: DocumentParserClient | None = None):
        self.client = client or DocumentParserClient()

    @property
    def supported_extensions(self) -> set[str]:
        return set(document_parser_config.enabled_extensions)

    def parse_or_raise(self, file_path: str) -> str:
        markdown = self.client.convert_file(file_path)
        return clean_markdown(markdown)

    def parse(self, file_path: str) -> str:
        try:
            return self.parse_or_raise(file_path)
        except DocumentParserClientError as exc:
            can_fallback = document_parser_config.fallback_to_local and exc.recoverable
            log_level = logging.WARNING if can_fallback else logging.ERROR
            logger.log(
                log_level,
                (
                    "Docling parse failed file=%s reason=%s recoverable=%s fallback_eligible=%s "
                    "status_code=%s endpoint=%s error=%s"
                ),
                file_path,
                exc.reason,
                exc.recoverable,
                can_fallback,
                exc.status_code,
                exc.endpoint,
                str(exc),
            )
            raise
