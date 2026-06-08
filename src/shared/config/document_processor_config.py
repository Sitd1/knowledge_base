from dotenv import load_dotenv
from pydantic_settings import SettingsConfigDict

from src.shared.config.base import ConfigBase


load_dotenv()


class DocumentProcessorConfig(ConfigBase):
    """
    Конфигурация для обработки и чанкинга документов.
    
    Переменные окружения (опционально):
        DOC_PROCESSOR_CHUNK_SIZE - размер чанка в символах (по умолчанию: 1000)
        DOC_PROCESSOR_CHUNK_OVERLAP - перекрытие между чанками (по умолчанию: 250)
        DOC_PROCESSOR_IS_SEPARATOR_REGEX - использовать ли regex для разделителей (по умолчанию: false)
    
    Примеры для экспериментов:
        - Малые чанки (детальный поиск): chunk_size=500, chunk_overlap=100
        - Средние чанки (баланс): chunk_size=1000, chunk_overlap=200
        - Большие чанки (контекст): chunk_size=2000, chunk_overlap=400
    """
    model_config = SettingsConfigDict(env_prefix="DOC_PROCESSOR_")
    
    # Размер чанка в символах (влияет на гранулярность поиска)
    chunk_size: int = 1000
    
    # Перекрытие между чанками для сохранения контекста на границах
    chunk_overlap: int = 250
    
    # Использовать ли regex для определения разделителей текста
    is_separator_regex: bool = False

    # --- Child chunk settings ---

    # Размер child-чанка в символах (~400 токенов)
    child_chunk_size: int = 1500

    # Перекрытие между child-чанками в символах (~50 токенов)
    child_chunk_overlap: int = 200

    # Если parent содержит меньше токенов — создаётся один child = parent (1:1)
    min_parent_token_count: int = 150


document_processor_config = DocumentProcessorConfig()


if __name__ == "__main__":
    print(document_processor_config)
