"""
Главный файл FastAPI приложения
Инициализирует приложение, подключает роутеры, настраивает CORS
"""
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.core.database import init_db, close_db
from app.api.v1.endpoints import auth


# ====== Настройка логирования ======

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ====== Lifespan events (startup/shutdown) ======

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Управление жизненным циклом приложения
    
    Выполняется при:
    - startup: при запуске приложения
    - shutdown: при остановке приложения
    """
    # === STARTUP ===
    logger.info("🚀 Запуск приложения...")
    
    # Инициализация БД (создание таблиц)
    # В продакшене лучше использовать Alembic миграции
    try:
        await init_db()
        logger.info("✅ База данных инициализирована")
    except Exception as e:
        logger.error(f"❌ Ошибка инициализации БД: {e}")
    
    # Здесь можно добавить другую инициализацию:
    # - Подключение к MinIO
    # - Создание bucket'ов
    # - Загрузка справочников
    # - Инициализация очередей задач и т.д.
    
    logger.info("✅ Приложение успешно запущено!")
    
    yield  # Приложение работает
    
    # === SHUTDOWN ===
    logger.info("🛑 Остановка приложения...")
    
    # Закрываем соединения с БД
    await close_db()
    logger.info("✅ Соединения с БД закрыты")
    
    logger.info("👋 Приложение остановлено")


# ====== Создание FastAPI приложения ======

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    # Customs Management System API
    
    Система управления перевозками и таможенными операциями.
    
    ## Основные возможности:
    
    * **Аутентификация** - JWT токены для безопасного доступа
    * **Управление фурами** - учёт транспортных средств
    * **Таможенные декларации** - регистрация и отслеживание деклараций
    * **Учёт затрат** - детализированный учёт расходов по типам
    * **Отчёты** - формирование отчётов в XLSX и PDF
    * **Файлы** - загрузка и хранение документов
    
    ## Аутентификация:
    
    1. Зарегистрируйтесь через `/api/v1/auth/register`
    2. Получите токены через `/api/v1/auth/login`
    3. Используйте access_token в заголовке: `Authorization: Bearer <token>`
    
    ## Роли:
    
    * **admin** - полный доступ ко всем ресурсам
    * **user** - доступ к своим данным
    * **viewer** - только просмотр
    """,
    docs_url="/docs",  # Swagger UI
    redoc_url="/redoc",  # ReDoc
    openapi_url="/openapi.json",
    lifespan=lifespan  # Lifecycle events
)


# ====== CORS (Cross-Origin Resource Sharing) ======

# Разрешаем запросы с frontend'а
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,  # Разрешённые origins
    allow_credentials=True,  # Разрешить cookies
    allow_methods=["*"],  # Разрешить все HTTP методы
    allow_headers=["*"],  # Разрешить все заголовки
)


# ====== Подключение роутеров ======

# Импортируем роутеры
from app.api.v1.endpoints import trucks, declarations, expenses, expense_types, reports

# Auth endpoints
app.include_router(
    auth.router,
    prefix=settings.API_V1_PREFIX
)

# Trucks endpoints
app.include_router(
    trucks.router,
    prefix=settings.API_V1_PREFIX
)

# Declarations endpoints
app.include_router(
    declarations.router,
    prefix=settings.API_V1_PREFIX
)

# Expenses endpoints
app.include_router(
    expenses.router,
    prefix=settings.API_V1_PREFIX
)

# Expense Types endpoints
app.include_router(
    expense_types.router,
    prefix=settings.API_V1_PREFIX
)

# Reports endpoints
app.include_router(
    reports.router,
    prefix=settings.API_V1_PREFIX
)

# TODO: Добавить остальные роутеры:
# app.include_router(users.router, prefix=settings.API_V1_PREFIX)
# app.include_router(attachments.router, prefix=settings.API_V1_PREFIX)


# ====== Базовые endpoints ======

@app.get(
    "/",
    tags=["Root"],
    summary="Корневой endpoint",
    description="Возвращает информацию о API"
)
async def root():
    """
    Корневой endpoint
    
    Проверка работоспособности API
    """
    return {
        "message": "Customs Management System API",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "redoc": "/redoc",
        "status": "running"
    }


@app.get(
    "/health",
    tags=["Root"],
    summary="Health check",
    description="Проверка состояния приложения"
)
async def health_check():
    """
    Health check endpoint
    
    Используется для мониторинга состояния приложения
    """
    return {
        "status": "healthy",
        "version": settings.APP_VERSION
    }


@app.get(
    "/api/v1",
    tags=["Root"],
    summary="API v1 info",
    description="Информация о версии API"
)
async def api_v1_info():
    """
    Информация о API v1
    """
    return {
        "version": "1.0",
        "endpoints": {
            "auth": f"{settings.API_V1_PREFIX}/auth",
            "users": f"{settings.API_V1_PREFIX}/users",
            "trucks": f"{settings.API_V1_PREFIX}/trucks",
            "declarations": f"{settings.API_V1_PREFIX}/declarations",
            "expenses": f"{settings.API_V1_PREFIX}/expenses",
            "expense-types": f"{settings.API_V1_PREFIX}/expense-types",
            "reports": f"{settings.API_V1_PREFIX}/reports"
        }
    }


# ====== Обработчики ошибок ======

@app.exception_handler(404)
async def not_found_handler(request, exc):
    """
    Обработчик ошибки 404 Not Found
    """
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "detail": "Ресурс не найден",
            "path": str(request.url)
        }
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """
    Обработчик ошибки 500 Internal Server Error
    """
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "Внутренняя ошибка сервера",
            "message": "Пожалуйста, обратитесь к администратору"
        }
    )


# ====== Точка входа для запуска ======

if __name__ == "__main__":
    import uvicorn
    
    # Запуск сервера
    # Для продакшена используйте gunicorn с uvicorn workers
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Hot reload в режиме разработки
        log_level="info"
    )