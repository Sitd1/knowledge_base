import asyncio
import sys
import os

# Это удалим и переделаем под Алембик
# Добавляем корень проекта в sys.path, чтобы импорты работали
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from src.shared.infrastructure.database import engine
from src.shared.infrastructure.database import Base

async def init_db():
    print("Initializing database...")
    async with engine.begin() as conn:
        # 1. Активируем pgvector
        print("Enabling pgvector extension...")
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        
        # 2. Пересоздаем таблицы (для смены размерности векторов)
        print("Dropping existing tables (if any)...")
        await conn.run_sync(Base.metadata.drop_all)
        
        print("Creating tables...")
        # Метод run_sync позволяет запускать синхронные функции (metadata.create_all) в асинхронном контексте
        await conn.run_sync(Base.metadata.create_all)
        
    print("Database initialization completed successfully!")

if __name__ == "__main__":
    asyncio.run(init_db())
