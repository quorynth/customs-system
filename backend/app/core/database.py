"""
Подключение к базе данных PostgreSQL
Использует SQLAlchemy для ORM и async драйвер asyncpg
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool
from typing import AsyncGenerator

from app.core.config import settings


# ====== Создание движка базы данных ======

# Преобразуем URL для async драйвера
# postgresql:// -> postgresql+asyncpg://
ASYNC_DATABASE_URL = settings.DATABASE_URL.replace(
    "postgresql://", "postgresql+asyncpg://"
)

# Создаём асинхронный движок
engine = create_async_engine(
    ASYNC_DATABASE_URL,
    # Настройки пула соединений
    pool_size=settings.DB_POOL_SIZE,  # Количество постоянных соединений
    max_overflow=settings.DB_MAX_OVERFLOW,  # Дополнительные соединения при нагрузке
    pool_timeout=settings.DB_POOL_TIMEOUT,  # Таймаут ожидания свободного соединения
    pool_pre_ping=True,  # Проверять соединение перед использованием
    echo=settings.DEBUG,  # Логировать SQL запросы в режиме отладки
)


# ====== Фабрика сессий ======

# Создаём фабрику для создания сессий БД
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Не истекать объекты после commit
    autocommit=False,  # Явный контроль транзакций
    autoflush=False,  # Явный контроль flush
)


# ====== Базовый класс для моделей ======

# Все модели будут наследоваться от этого класса
Base = declarative_base()


# ====== Dependency для FastAPI ======

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency для получения сессии БД в endpoints
    
    Использование в FastAPI:
        @app.get("/users")
        async def get_users(db: AsyncSession = Depends(get_db)):
            result = await db.execute(select(User))
            return result.scalars().all()
    
    Yields:
        AsyncSession: Сессия базы данных
    """
    # Создаём новую сессию
    async with AsyncSessionLocal() as session:
        try:
            # Передаём сессию в endpoint
            yield session
            # Если всё прошло успешно, commit
            await session.commit()
        except Exception:
            # При ошибке откатываем транзакцию
            await session.rollback()
            raise
        finally:
            # В любом случае закрываем сессию
            await session.close()


# ====== Утилиты для работы с БД ======

async def init_db() -> None:
    """
    Инициализация базы данных
    Создаёт все таблицы, если их нет
    
    ВАЖНО: В продакшене лучше использовать Alembic миграции!
    """
    async with engine.begin() as conn:
        # Создаём все таблицы из Base.metadata
        await conn.run_sync(Base.metadata.create_all)


async def drop_db() -> None:
    """
    Удаление всех таблиц
    ОСТОРОЖНО: Используйте только для тестов!
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def close_db() -> None:
    """
    Закрытие всех соединений с БД
    Вызывается при остановке приложения
    """
    await engine.dispose()