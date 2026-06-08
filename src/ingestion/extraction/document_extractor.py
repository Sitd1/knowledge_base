import os
import shutil
import tempfile
import asyncio
import logging
from pathlib import Path
from typing import Union, BinaryIO, Any, Optional

from src.ingestion.extraction.parsers.registry import ParserRegistry
from src.shared.domain.core.entities.document import ExtractedDocument

logger = logging.getLogger(__name__)


class DocumentExtractor:
    def __init__(self):
        self.parser_registry = ParserRegistry()

    async def process_file(
        self, 
        file_content: Union[BinaryIO, bytes], 
        file_name: str,
        meta_info: Optional[dict[str, Any]] = None
    ) -> ExtractedDocument:
        """
        Processes a file stream and extracts its content.
        
        Args:
            file_content: The file content as bytes or a file-like object.
            file_name: The original name of the file.
            meta_info: Any additional info.
        Returns:
            ExtractedDocument entity containing content and metadata.
        """
        if meta_info is None:
            meta_info = {}

        suffix = Path(file_name).suffix.lower()
        
        # 1. Save to temp file
        tmp_path = self._save_to_temp(file_content, suffix)
        
        try:
            loop = asyncio.get_running_loop()
            
            # 2. Extract content
            content_markdown = await loop.run_in_executor(
                None, self._extract_and_clean_text, tmp_path, suffix
            )
            # 3. Get file size
            stat = os.stat(tmp_path)
            file_size = stat.st_size

            return ExtractedDocument(
                content_markdown=content_markdown,
                file_name=file_name,
                extension=suffix,
                file_size=file_size,
                meta_info=meta_info
            )

        finally:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError as e:
                    logger.warning(f"Failed to remove temp file {tmp_path}: {e}")

    def _save_to_temp(self, file_content: Union[BinaryIO, bytes], suffix: str) -> str:
        """
        Saves content to a temporary file and returns the path.
        """
        tmp_path = None
        try:
            # Create temp file but don't delete it on close
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp_path = tmp.name
                if hasattr(file_content, 'read'):
                    if hasattr(file_content, 'seek'):
                        file_content.seek(0)
                    shutil.copyfileobj(file_content, tmp)
                else:
                    tmp.write(file_content)
                
                # Ensure data is written to disk
                tmp.flush()
                os.fsync(tmp.fileno())
            
            # File is closed here
            return tmp_path
            
        except Exception as e:
            logger.error(f"Error writing temp file: {e}")
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
            raise

    def _extract_and_clean_text(self, file_path: str, extension: str) -> str:
        parser = self.parser_registry.get_parser(extension)
        if not parser:
            raise ValueError(f"No parser found for extension: {extension}")
        
        text_content = parser.parse(file_path)
        return text_content
