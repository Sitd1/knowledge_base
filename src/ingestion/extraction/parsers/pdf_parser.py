# import logging
# from docling.document_converter import DocumentConverter, PdfFormatOption
# from docling.datamodel.base_models import InputFormat
# from docling.datamodel.pipeline_options import PdfPipelineOptions, TableFormerMode
#
# from src.ingestion.extraction.parsers.base import BaseParser
# from src.ingestion.extraction.text_cleaner import clean_markdown
#
# logger = logging.getLogger(__name__)
#
#
# class PdfParser(BaseParser):
#     """
#     Универсальный парсер на базе Docling.
#     Заменяет собой docx, pdf и pptx парсеры.
#     """
#
#     def __init__(self):
#         # Инициализируем конвертер один раз при создании парсера
#         # 1. Настройка для глубокого анализа (таблицы + структура)
#         pipeline_options = PdfPipelineOptions(
#             do_table_structure=True,
#             do_ocr=True,
#
#         )
#         pipeline_options.table_structure_options.mode = TableFormerMode.ACCURATE  # use more accurate TableFormer model
#
#         self.converter = DocumentConverter(
#             format_options={
#                 InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
#             }
#         )
#
#     @property
#     def supported_extensions(self) -> set[str]:
#         return {".pdf"}
#
#     def parse(self, file_path: str) -> str:
#         try:
#             # Конвертация в один вызов
#             result = self.converter.convert(file_path)
#
#             # Экспорт в Markdown — Docling сам почистит текст,
#             # правильно оформит таблицы и заголовки.
#             markdown_content = result.document.export_to_markdown()
#
#             # Дополнительная очистка: удаляем двойные пробелы и лишние пустые строки
#             cleaned_content = clean_markdown(markdown_content)
#
#             return cleaned_content
#
#         except Exception as e:
#             logger.error(f"Docling error parsing {file_path}: {e}")
#             return f"Error: {str(e)}"
