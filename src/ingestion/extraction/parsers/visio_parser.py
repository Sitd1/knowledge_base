import os
import logging
from pathlib import Path
from src.ingestion.extraction.parsers.base import BaseParser

logger = logging.getLogger(__name__)

try:
    from vsdx import VisioFile
except ImportError:
    VisioFile = None

try:
    import olefile
except ImportError:
    olefile = None


class VisioParser(BaseParser):
    @property
    def supported_extensions(self) -> set[str]:
        return {
            ".vsdx",
            # ".vsd" # эта штука не парсится :(
        }

    def parse(self, file_path: str) -> str:
        if VisioFile is None:
            return "Error: 'vsdx' library not installed. Run `pip install vsdx`."

        file_extension = Path(file_path).suffix.lower()
        markdown_lines = []
        markdown_lines.append(f"# Visio Document: {os.path.basename(file_path)}")

        # Проверка на старый формат VSD (бинарный OLE формат)
        if file_extension == ".vsd":
            return self._parse_vsd(file_path, markdown_lines)

        # Парсинг современного формата VSDX (XML-based)
        try:
            with VisioFile(file_path) as visio:
                for page in visio.pages:
                    markdown_lines.append(f"## Page: {page.name}")

                    # 1. Извлекаем основной текст из всех фигур (включая группы)
                    markdown_lines.append("### Shapes and Content:")

                    # Используем all_shapes, чтобы залезть внутрь групп
                    for shape in page.all_shapes:
                        text = shape.text.strip() if shape.text else ""
                        if text:
                            # Добавляем ID фигуры, чтобы на него можно было сослаться в связях
                            markdown_lines.append(f"- [{shape.ID}] {text} (Type: {shape.shape_type})")

                    # 2. Извлекаем логику связей (Connectors)
                    # Это превращает набор слов в описание процесса
                    markdown_lines.append("\n### Process Logic (Connectors):")
                    connections_found = False

                    for shape in page.all_shapes:
                        # Проверяем, является ли фигура коннектором
                        if hasattr(shape, 'is_connector') and shape.is_connector:
                            # Пытаемся понять, что он соединяет
                            begin_shape = getattr(shape, 'begin_shape', None)
                            end_shape = getattr(shape, 'end_shape', None)
                            conn_text = shape.text.strip() if shape.text else "-->"

                            if begin_shape and end_shape:
                                b_text = begin_shape.text.strip() if begin_shape.text else f"Shape_{begin_shape.ID}"
                                e_text = end_shape.text.strip() if end_shape.text else f"Shape_{end_shape.ID}"
                                markdown_lines.append(f"- {b_text} --({conn_text})--> {e_text}")
                                connections_found = True

                    if not connections_found:
                        markdown_lines.append("*No logical connections detected.*")

        except Exception as e:
            logger.error(f"Visio parse error: {e}")
            return f"Error parsing Visio file: {str(e)}"

        return "\n".join(markdown_lines)

    def _parse_vsd(self, file_path: str, markdown_lines: list) -> str:
        """Парсинг старого бинарного формата VSD (Visio 2003 и ранее)"""

        # Попытка 1: Использовать vsdx библиотеку (поддерживает некоторые VSD файлы)
        try:
            logger.info(f"Attempting to parse VSD file with vsdx library: {file_path}")
            with VisioFile(file_path) as visio:
                for page in visio.pages:
                    markdown_lines.append(f"## Page: {page.name}")
                    markdown_lines.append("### Shapes and Content:")

                    for shape in page.all_shapes:
                        text = shape.text.strip() if shape.text else ""
                        if text:
                            markdown_lines.append(f"- [{shape.ID}] {text} (Type: {shape.shape_type})")

                    markdown_lines.append("\n### Process Logic (Connectors):")
                    connections_found = False

                    for shape in page.all_shapes:
                        if hasattr(shape, 'is_connector') and shape.is_connector:
                            begin_shape = getattr(shape, 'begin_shape', None)
                            end_shape = getattr(shape, 'end_shape', None)
                            conn_text = shape.text.strip() if shape.text else "-->"

                            if begin_shape and end_shape:
                                b_text = begin_shape.text.strip() if begin_shape.text else f"Shape_{begin_shape.ID}"
                                e_text = end_shape.text.strip() if end_shape.text else f"Shape_{end_shape.ID}"
                                markdown_lines.append(f"- {b_text} --({conn_text})--> {e_text}")
                                connections_found = True

                    if not connections_found:
                        markdown_lines.append("*No logical connections detected.*")

                logger.info(f"Successfully parsed VSD file: {file_path}")
                return "\n".join(markdown_lines)

        except Exception as e:
            logger.warning(f"vsdx library failed to parse VSD file: {e}")

            # Попытка 2: Базовый парсинг через olefile для извлечения метаданных и текста
            if olefile is None:
                markdown_lines.append("\n## VSD Format Notice")
                markdown_lines.append(
                    "This is an older VSD format file. For better parsing results, "
                    "install 'olefile' library: `pip install olefile`"
                )
                markdown_lines.append(f"\n**Parsing Error**: {str(e)}")
                return "\n".join(markdown_lines)

            try:
                logger.info(f"Attempting basic VSD parsing with olefile: {file_path}")
                return self._parse_vsd_with_olefile(file_path, markdown_lines)
            except Exception as ole_error:
                logger.error(f"Failed to parse VSD file with olefile: {ole_error}")
                markdown_lines.append("\n## VSD Parsing Error")
                markdown_lines.append(
                    f"Unable to parse this VSD file. The file may be corrupted or use an unsupported VSD version."
                )
                markdown_lines.append(f"\n**Error Details**: {str(ole_error)}")
                markdown_lines.append(
                    "\n**Recommendation**: Convert this file to VSDX format using Microsoft Visio for better compatibility."
                )
                return "\n".join(markdown_lines)

    def _parse_vsd_with_olefile(self, file_path: str, markdown_lines: list) -> str:
        """Базовый парсинг VSD файла через olefile для извлечения текстового содержимого"""

        if not olefile.isOleFile(file_path):
            raise ValueError("File is not a valid OLE/VSD file")

        ole = olefile.OleFileIO(file_path)

        try:
            markdown_lines.append("\n## VSD File Contents (Basic Parsing)")
            markdown_lines.append(
                "*Note: This is a legacy VSD format. Parsing capabilities are limited. "
                "For full feature extraction, convert to VSDX format.*"
            )

            # Извлекаем метаданные
            metadata = ole.get_metadata()
            if metadata:
                markdown_lines.append("\n### Document Metadata:")
                if metadata.title:
                    markdown_lines.append(f"- **Title**: {metadata.title}")
                if metadata.author:
                    markdown_lines.append(f"- **Author**: {metadata.author}")
                if metadata.subject:
                    markdown_lines.append(f"- **Subject**: {metadata.subject}")
                if metadata.comments:
                    markdown_lines.append(f"- **Comments**: {metadata.comments}")

            # Пытаемся извлечь текстовое содержимое из потоков
            markdown_lines.append("\n### Document Structure:")
            extracted_texts = []

            for entry in ole.listdir():
                stream_path = "/".join(entry)
                
                # Пытаемся извлечь текст из некоторых известных потоков
                if any(keyword in stream_path.lower() for keyword in ["visio", "page", "shape"]):
                    try:
                        stream_data = ole.openstream(entry).read()
                        
                        # Пробуем разные кодировки
                        for encoding in ['utf-16le', 'utf-8', 'cp1251', 'latin-1']:
                            try:
                                decoded = stream_data.decode(encoding, errors='ignore')
                                # Извлекаем только ASCII и кириллические символы
                                clean_text = ''.join(c for c in decoded if (
                                    (32 <= ord(c) <= 126) or  # ASCII printable
                                    (0x0400 <= ord(c) <= 0x04FF) or  # Cyrillic
                                    c in '\n\t '
                                ))
                                
                                # Разбиваем на слова и фильтруем осмысленные
                                words = clean_text.split()
                                meaningful_words = [w for w in words if len(w) >= 3 and any(c.isalpha() for c in w)]
                                
                                if len(meaningful_words) >= 2:
                                    # Формируем осмысленный текст из слов
                                    text_chunk = ' '.join(meaningful_words[:50])
                                    if text_chunk and text_chunk not in extracted_texts:
                                        extracted_texts.append(text_chunk)
                                        break
                            except:
                                continue
                    except:
                        pass

            if extracted_texts:
                markdown_lines.append("\n### Extracted Content:")
                for i, text in enumerate(extracted_texts[:10], 1):  # Ограничиваем первыми 10 фрагментами
                    markdown_lines.append(f"\n**Fragment {i}:**")
                    markdown_lines.append(text[:300] + ("..." if len(text) > 300 else ""))
            else:
                markdown_lines.append(
                    "\n*Note: Unable to extract readable text content from this VSD file. "
                    "The file structure is intact but text extraction is limited for legacy VSD format. "
                    "Please convert to VSDX format for full text extraction.*"
                )

        finally:
            ole.close()

        return "\n\n".join(markdown_lines)