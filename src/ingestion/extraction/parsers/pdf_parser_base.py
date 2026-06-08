import logging
import pypdf
import pdfplumber
from src.ingestion.extraction.parsers.base import BaseParser

logger = logging.getLogger(__name__)


class PdfParser(BaseParser):
    """
    Парсер для PDF файлов.
    Использует pdfplumber для извлечения текста и таблиц,
    с fallback на pypdf для простого извлечения текста.
    """

    def __init__(self):
        pass

    @property
    def supported_extensions(self) -> set[str]:
        return {".pdf"}

    def parse(self, file_path: str) -> str:
        markdown_lines = []

        try:
            # Пробуем pdfplumber для лучшего извлечения таблиц
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    markdown_lines.append(f"## Page {page_num}")

                    # Извлекаем текст
                    text = page.extract_text()
                    if text:
                        markdown_lines.append(text.strip())

                    # Извлекаем таблицы
                    tables = page.extract_tables()
                    if tables:
                        markdown_lines.append("\n### Tables:")
                        for i, table in enumerate(tables, 1):
                            markdown_lines.append(f"\n**Table {i}:**")
                            markdown_lines.append(self._table_to_markdown(table))

                    markdown_lines.append("")  # Разделитель между страницами

            return "\n\n".join(markdown_lines)

        except Exception as e:
            logger.warning(f"pdfplumber failed for {file_path}, trying pypdf: {e}")

            # Fallback на pypdf для простого извлечения текста
            try:
                with open(file_path, 'rb') as file:
                    reader = pypdf.PdfReader(file)
                    for page_num, page in enumerate(reader.pages, 1):
                        markdown_lines.append(f"## Page {page_num}")
                        text = page.extract_text()
                        if text:
                            markdown_lines.append(text.strip())

                return "\n\n".join(markdown_lines)
            except Exception as e2:
                logger.error(f"Error parsing PDF {file_path}: {e2}")
                return f"Error parsing PDF file: {str(e2)}"

    def _table_to_markdown(self, table) -> str:
        """Конвертирует таблицу из PDF в Markdown формат"""
        if not table or not table[0]:
            return ""

        markdown_table = []

        # Заголовок
        header = "| " + " | ".join(str(cell) if cell else "" for cell in table[0]) + " |"
        markdown_table.append(header)
        separator = "| " + " | ".join(["---"] * len(table[0])) + " |"
        markdown_table.append(separator)

        # Остальные строки
        for row in table[1:]:
            markdown_table.append("| " + " | ".join(str(cell) if cell else "" for cell in row) + " |")

        return "\n".join(markdown_table)
