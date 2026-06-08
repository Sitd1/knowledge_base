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
