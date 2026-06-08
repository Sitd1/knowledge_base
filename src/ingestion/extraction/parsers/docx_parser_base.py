import logging
from docx import Document
from src.ingestion.extraction.parsers.base import BaseParser

logger = logging.getLogger(__name__)


class DocxParser(BaseParser):
    """
    Парсер для DOCX файлов с помощью python-docx.
    Извлекает параграфы, таблицы и форматирование.
    """

    def __init__(self):
        pass

    @property
    def supported_extensions(self) -> set[str]:
        # Docling заменяет вам сразу пачку парсеров
        return {".docx"}  # ".pptx", ".xlsx"

    def parse(self, file_path: str) -> str:
        try:
            doc = Document(file_path)
            markdown_lines = []

            for element in doc.element.body:
                # Обработка параграфов
                if element.tag.endswith('p'):
                    for paragraph in doc.paragraphs:
                        if paragraph._element == element:
                            text = paragraph.text.strip()
                            if not text:
                                continue

                            # Определяем уровень заголовка
                            if paragraph.style.name.startswith('Heading'):
                                try:
                                    level = int(paragraph.style.name.split()[-1])
                                    markdown_lines.append(f"{'#' * level} {text}")
                                except:
                                    markdown_lines.append(f"## {text}")
                            elif paragraph.style.name == 'Title':
                                markdown_lines.append(f"# {text}")
                            else:
                                markdown_lines.append(text)
                            break

                # Обработка таблиц
                elif element.tag.endswith('tbl'):
                    for table in doc.tables:
                        if table._element == element:
                            markdown_lines.append(self._table_to_markdown(table))
                            break

            return "\n".join(markdown_lines)
        except Exception as e:
            logger.error(f"Error parsing DOCX {file_path}: {e}")
            return f"Error parsing DOCX file: {str(e)}"

    def _table_to_markdown(self, table) -> str:
        """Конвертирует таблицу Word в Markdown формат"""
        rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            rows.append(cells)

        if not rows:
            return ""

        # Создаем Markdown таблицу
        markdown_table = []

        # Заголовок
        if rows:
            header = "| " + " | ".join(rows[0]) + " |"
            markdown_table.append(header)
            separator = "| " + " | ".join(["---"] * len(rows[0])) + " |"
            markdown_table.append(separator)

        # Остальные строки
        for row in rows[1:]:
            markdown_table.append("| " + " | ".join(row) + " |")

        return "\n".join(markdown_table)
