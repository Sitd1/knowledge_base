import logging
import pandas as pd

from src.ingestion.extraction.parsers.base import BaseParser

logger = logging.getLogger(__name__)


class SpreadsheetParser(BaseParser):
    """
    Парсер для табличных файлов (XLSX, XLS, CSV).
    Использует pandas для чтения и конвертации в Markdown таблицы.
    """
    
    @property
    def supported_extensions(self) -> set[str]:
        return {".xlsx", ".xls", ".csv"}
    
    def parse(self, file_path: str) -> str:
        extension = file_path.lower().split('.')[-1]
        markdown_lines = []
        
        try:
            if extension == "csv":
                df = pd.read_csv(file_path)
                processed_df = self._process_data(df)
                markdown_lines.append(
                    processed_df.to_markdown(index=False, tablefmt="github")
                )
            else:
                # Получаем наименование листов
                sheet_names = pd.ExcelFile(file_path).sheet_names
            
                for sheet_name in sheet_names:

                    df = pd.read_excel(file_path, sheet_name)
                    markdown_lines.append(f"# sheet_name: {sheet_name}")
                    if not df.empty:
                        # tablefmt="github" создает чистый Markdown
                        processed_df = self._process_data(df)
                        markdown_lines.append(processed_df.to_markdown(index=False, tablefmt="github"))
                    else:
                        markdown_lines.append("*Empty sheet*")
        except Exception as e:
            logger.error(f"Error parsing spreadsheet {file_path}: {e}")
            return f"Error parsing spreadsheet: {str(e)}"
        
        return "\n\n".join(markdown_lines)

    def _find_first_data_row(self, df: pd.DataFrame) -> int:
        """Находит индекс первой непустой строки"""
        for idx, row in df.iterrows():
            if not row.isna().all():  # если строка не полностью пустая
                return idx
        return 0

    def _process_data(self, data: pd.DataFrame) -> pd.DataFrame:
        # Находим первую непустую строку
        first_row = self._find_first_data_row(data)

        # Обрезаем DataFrame начиная с первой непустой строки
        if first_row > 0:
            data = data.iloc[first_row:].reset_index(drop=True)

        # Удаляем все пустые строки (включая посередине)
        nan_rows = data.isna().all(axis=1)
        processed_data = data[~nan_rows]


        # Удаляем все пустые колонки (включая посередине)
        nan_cols = data.isna().all(axis=0)
        nan_cols_names = nan_cols[nan_cols].index
        processed_data = processed_data.drop(columns=nan_cols_names)

        # заменяем nan ''
        processed_data = processed_data.fillna('')

        return processed_data
