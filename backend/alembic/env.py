"""
Alembic environment configuration
Настройка для автоматической генерации миграций
"""
from logging.config import fileConfig
from sqlalchemy import engine_from_config
from sqlalchemy import pool
from alembic import context
import sys
from pathlib import Path

# Добавляем корневую директорию проекта в sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Импортируем настройки и модели
from app.core.config import settings
from app.core.database import Base
# ВАЖНО: Импортируем все модели, чтобы Alembic их увидел
from app.models.models import (
    User, Truck, Declaration, ExpenseType, 
    Expense, Attachment, AuditLog
)


# Alembic Config объект
config = context.config

# Настраиваем логирование из alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Устанавливаем URL БД из настроек приложения
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

# Метаданные для автогенерации миграций
# Base.metadata содержит информацию о всех таблицах
target_metadata = Base.metadata


# ====== Функция для исключения таблиц из автогенерации ======

def include_object(object, name, type_, reflected, compare_to):
    """
    Фильтрует объекты для автогенерации миграций
    
    Args:
        object: SQLAlchemy объект
        name: Имя объекта
        type_: Тип объекта (table, column, index, etc.)
        reflected: Отражён ли объект из БД
        compare_to: Объект для сравнения
        
    Returns:
        bool: True если объект должен быть включён в миграцию
    """
    # Исключаем временные таблицы Alembic
    if type_ == "table" and name == "alembic_version":
        return False
    
    # Можно добавить другие исключения
    # Например, не трогать таблицы с определённым префиксом:
    # if type_ == "table" and name.startswith("temp_"):
    #     return False
    
    return True


def run_migrations_offline() -> None:
    """
    Запуск миграций в 'offline' режиме
    
    В этом режиме не требуется активное подключение к БД.
    Генерируется SQL скрипт, который можно выполнить вручную.
    
    Использование:
        alembic upgrade head --sql > migration.sql
    """
    url = config.get_main_option("sqlalchemy.url")
    
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,  # Сравнивать типы колонок
        compare_server_default=True,  # Сравнивать DEFAULT значения
        include_object=include_object  # Фильтр объектов
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """
    Запуск миграций в 'online' режиме
    
    В этом режиме требуется активное подключение к БД.
    Миграции применяются напрямую.
    
    Использование:
        alembic upgrade head
    """
    # Создаём connection pool
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,  # Не используем пул для миграций
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,  # Сравнивать типы колонок
            compare_server_default=True,  # Сравнивать DEFAULT значения
            include_object=include_object,  # Фильтр объектов
            # Дополнительные опции для PostgreSQL
            render_as_batch=False,  # Не использовать batch mode (для SQLite)
        )

        with context.begin_transaction():
            context.run_migrations()


# ====== Запуск миграций ======

if context.is_offline_mode():
    # Offline режим (генерация SQL)
    run_migrations_offline()
else:
    # Online режим (применение к БД)
    run_migrations_online()