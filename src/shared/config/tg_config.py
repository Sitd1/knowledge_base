from src.shared.config.base import ConfigBase


class TgConfig(ConfigBase):
    tg_bot_token: str = None
    
    # Дефолтные значения для загрузки документов из Telegram
    default_stream_name: str = "Telegram"
    default_stage_name: str = "Auto"
    default_project_name: str = "Common"

tg_config = TgConfig()
