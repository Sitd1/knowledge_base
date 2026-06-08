import uvicorn
import logging
# import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from src.api.router import api_router
from src.shared.config.base import ConfigBase
# from src.tg_api.bot import start_bot
from src.shared.config.logger_utils import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

config = ConfigBase()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # # Запуск телеграм бота в фоне
    # bot_task = asyncio.create_task(start_bot())
    # logger.info("Background task for Telegram bot started")
    yield
    # # Остановка бота (aiogram сам закроется при завершении процесса,
    # # но можно добавить явную остановку если нужно)
    # bot_task.cancel()
    # try:
    #     await bot_task
    # except asyncio.CancelledError:
    #     logger.info("Background task for Telegram bot stopped")

app = FastAPI(
    title="Knowledge Base PMO API",
    description="RAG-based knowledge base for PMO",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(api_router, prefix="/api")

@app.get("/health")
async def health_check():
    return {"status": "ok"}

if __name__ == "__main__":
    uvicorn.run("src.main:app", host=config.app_host, port=config.app_port, reload=True)
