import logging
from pptx import Presentation
from src.ingestion.extraction.parsers.base import BaseParser

logger = logging.getLogger(__name__)


class PptxParser(BaseParser):
    """
    Парсер для PPTX файлов с помощью python-pptx.
    Извлекает текст со слайдов, заметки и таблицы.
    """

    @property
    def supported_extensions(self) -> set[str]:
        return {".pptx"}

    def parse(self, file_path: str) -> str:
        try:
            prs = Presentation(file_path)
            markdown_lines = []

            for slide_num, slide in enumerate(prs.slides, 1):
                markdown_lines.append(f"## Slide {slide_num}")

                # Извлекаем текст из всех фигур на слайде
                slide_text = []
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_text.append(shape.text.strip())

                    # Обработка таблиц
                    if shape.shape_type == 19:  # 19 = MSO_SHAPE_TYPE.TABLE
                        try:
                            table_md = self._table_to_markdown(shape.table)
                            if table_md:
                                slide_text.append("\n### Table:\n" + table_md)
                        except AttributeError:
                            # Если у shape нет таблицы, пропускаем
                            pass

                if slide_text:
                    markdown_lines.append("\n".join(slide_text))

                # Извлекаем заметки
                if slide.has_notes_slide:
                    notes_text = slide.notes_slide.notes_text_frame.text.strip()
                    if notes_text:
                        markdown_lines.append(f"\n**Notes:** {notes_text}")

                markdown_lines.append("")  # Разделитель между слайдами

            return "\n\n".join(markdown_lines)

        except Exception as e:
            logger.error(f"Error parsing PPTX {file_path}: {e}")
            return f"Error parsing PPTX file: {str(e)}"

    def _table_to_markdown(self, table) -> str:
        """Конвертирует таблицу из PowerPoint в Markdown формат"""
        try:
            rows = []
            for row in table.rows:
                cells = [cell.text.strip() for cell in row.cells]
                rows.append(cells)

            if not rows:
                return ""

            markdown_table = []

            # Заголовок
            header = "| " + " | ".join(rows[0]) + " |"
            markdown_table.append(header)
            separator = "| " + " | ".join(["---"] * len(rows[0])) + " |"
            markdown_table.append(separator)

            # Остальные строки
            for row in rows[1:]:
                markdown_table.append("| " + " | ".join(row) + " |")

            return "\n".join(markdown_table)
        except Exception as e:
            logger.error(f"Error converting PPTX table to markdown: {e}")
            return ""

#
# import logging
# from docling.document_converter import DocumentConverter
#
# from src.ingestion.extraction.parsers.base import BaseParser
#
# logger = logging.getLogger(__name__)
#
# class PptxParser(BaseParser):
#     """
#
#     """
#
#     def __init__(self):
#         # Инициализируем конвертер один раз при создании парсера
#         self.converter = DocumentConverter()
#
#     @property
#     def supported_extensions(self) -> set[str]:
#         # Docling заменяет вам сразу пачку парсеров
#         return {".pptx"}
#
#     def parse(self, file_path: str) -> str:
#         try:
#             # Конвертация в один вызов
#             result = self.converter.convert(file_path)
#
#             # Экспорт в Markdown — Docling сам почистит текст,
#             # правильно оформит таблицы и заголовки.
#             return result.document.export_to_markdown()
#
#         except Exception as e:
#             logger.error(f"Docling error parsing {file_path}: {e}")
#             return f"Error: {str(e)}"
