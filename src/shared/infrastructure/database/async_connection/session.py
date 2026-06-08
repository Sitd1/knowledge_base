from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from typing import AsyncGenerator

from src.shared.infrastructure.database.async_connection.engine import engine as async_engine

# Фабрика сессий
async_session_maker = async_sessionmaker(
    async_engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Объекты остаются доступными после коммита
    autocommit=False,
    autoflush=False,
)


# Контекстный менеджер для работы с сессией
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Асинхронный генератор для получения сессии БД (FastAPI Dependency).

    Использование:
        @app.get("/items")
        async def get_items(session: AsyncSession = Depends(get_session)):
            ...
    """
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# # Dependency для FastAPI (если используете)
# async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
#     """
#     Dependency для FastAPI эндпоинтов.
#
#     Использование:
#         @app.get("/items")
#         async def get_items(session: AsyncSession = Depends(get_db_session)):
#             ...
#     """
#     async with get_session() as session:
#         yield session

# декоратор для создания сессий
# def connection(method):
#     """Как работает этот декоратор:
#         connection принимает исходную функцию для обёртки.
#         wrapper — это функция-обёртка, которая принимает все аргументы исходной функции.
#         async with async_session_maker() автоматически создаёт и закрывает сессию в асинхронном режиме, освобождая вас от необходимости управлять сессией вручную.
#         Сессия передаётся в исходную функцию через аргумент session.
#         В случае ошибки выполняется откат транзакции через rollback(), а затем сессия закрывается.
#     """
#     async def wrapper(*args, **kwargs):
#         async with async_session_maker() as session:
#             try:
#                 # Явно не открываем транзакции, так как они уже есть в контексте
#                 return await method(*args, session=session, **kwargs)
#             except Exception as e:
#                 await session.rollback()  # Откатываем сессию при ошибке
#                 raise e  # Поднимаем исключение дальше
#             finally:
#                 await session.close()  # Закрываем сессию
#
#     return wrapper
