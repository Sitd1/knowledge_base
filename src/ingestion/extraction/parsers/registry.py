import logging
from typing import Dict, Optional

from src.shared.config.document_parser_config import document_parser_config
from src.ingestion.extraction.parsers.base import BaseParser
from src.ingestion.extraction.parsers.docling_remote_parser import DoclingRemoteParser
from src.ingestion.extraction.parsers.docx_parser_base import DocxParser
from src.ingestion.extraction.parsers.pdf_parser_base import PdfParser
from src.ingestion.extraction.parsers.pptx_parser_base import PptxParser
from src.ingestion.extraction.parsers.spreadsheet_parser import SpreadsheetParser
from src.ingestion.extraction.parsers.text_parser import TextParser
from src.ingestion.extraction.parsers.visio_parser import VisioParser
from src.ingestion.extraction.parsers.xml_parser import XMLStructureParser
from src.shared.infrastructure.clients.document_parser import DocumentParserClientError
# from src.ingestion.extraction.parsers.mpp_parser import MppParser

logger = logging.getLogger(__name__)


class RemoteWithLocalFallbackParser(BaseParser):
    """
    Routes parsing to remote parser and falls back to local parser when allowed.
    """

    def __init__(self, extension: str, remote_parser: DoclingRemoteParser, local_parser: BaseParser):
        self._extension = extension.lower()
        self._remote_parser = remote_parser
        self._local_parser = local_parser

    @property
    def supported_extensions(self) -> set[str]:
        return {self._extension}

    def parse(self, file_path: str) -> str:
        try:
            return self._remote_parser.parse_or_raise(file_path)
        except DocumentParserClientError as exc:
            can_fallback = document_parser_config.fallback_to_local and exc.recoverable
            if can_fallback:
                logger.warning(
                    (
                        "Falling back to local parser for extension=%s reason=%s recoverable=%s "
                        "status_code=%s endpoint=%s error=%s"
                    ),
                    self._extension,
                    exc.reason,
                    exc.recoverable,
                    exc.status_code,
                    exc.endpoint,
                    str(exc),
                )
                return self._local_parser.parse(file_path)

            logger.error(
                (
                    "Remote parser failed without fallback extension=%s reason=%s recoverable=%s "
                    "status_code=%s endpoint=%s error=%s"
                ),
                self._extension,
                exc.reason,
                exc.recoverable,
                exc.status_code,
                exc.endpoint,
                str(exc),
            )
            raise


class ParserRegistry:
    def __init__(self):
        self._parsers: Dict[str, BaseParser] = {}
        self._register_defaults()

    def _register_defaults(self):
        """
        Registers default parsers.
        """
        local_parsers = [
            DocxParser(),
            PdfParser(),
            PptxParser(),
            SpreadsheetParser(),
            TextParser(),
            VisioParser(),
            XMLStructureParser(),
            # MppParser(),
        ]

        for parser in local_parsers:
            self.register(parser)

        self._register_remote_overrides()

    def _register_remote_overrides(self) -> None:
        """
        Replaces local parsers with remote+fallback wrappers for configured extensions.
        """
        if document_parser_config.local:
            logger.info("Document parser remote mode disabled; using local parsers only")
            return

        remote_parser = DoclingRemoteParser()
        for extension in remote_parser.supported_extensions:
            local_parser = self._parsers.get(extension)
            if local_parser is None:
                logger.warning(
                    "Remote parser configured for %s but no local parser exists; skipping override",
                    extension,
                )
                continue

            self._parsers[extension] = RemoteWithLocalFallbackParser(
                extension=extension,
                remote_parser=remote_parser,
                local_parser=local_parser,
            )
            logger.info(
                "Registered remote parser override for %s with fallback_to_local=%s",
                extension,
                document_parser_config.fallback_to_local,
            )

    def register(self, parser: BaseParser):
        """
        Registers a parser for its supported extensions.
        """
        for ext in parser.supported_extensions:
            self._parsers[ext.lower()] = parser

    def get_parser(self, extension: str) -> Optional[BaseParser]:
        """
        Returns a parser for the given extension.
        """
        return self._parsers.get(extension.lower())
