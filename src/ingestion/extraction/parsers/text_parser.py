import logging
from src.ingestion.extraction.parsers.base import BaseParser


logger = logging.getLogger(__name__)


class TextParser(BaseParser):
    """
    Парсер для обычных текстовых файлов (TXT, MD).
    Читает содержимое файла с автоопределением кодировки.
    """
    
    @property
    def supported_extensions(self) -> set[str]:
        return {".txt", ".md"}
    
    def parse(self, file_path: str) -> str:
        try:
            # Пробуем разные кодировки
            for encoding in ['utf-8', 'utf-8-sig', 'cp1251', 'latin-1']:
                try:
                    with open(file_path, 'r', encoding=encoding) as f:
                        return f.read()
                except UnicodeDecodeError:
                    continue
            
            # Если все кодировки не сработали
            logger.error(f"Could not decode {file_path} with any encoding")
            return "Error: Could not decode file with standard encodings"
            
        except Exception as e:
            logger.error(f"Error parsing text file {file_path}: {e}")
            return f"Error parsing text file: {str(e)}"
