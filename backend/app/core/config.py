"""
Конфигурация приложения
"""
from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Класс настроек приложения"""
    
    # Основные настройки
    APP_NAME: str = "Customs Management System"
    APP_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"
    DEBUG: bool = True
    
    # База данных
    DATABASE_URL: str = "postgresql://customs_user:customs_pass_2025@localhost:5432/customs_app"
    
    DB_POOL_SIZE: int = 5
    DB_MAX_OVERFLOW: int = 10
    DB_POOL_TIMEOUT: int = 30
    
    # JWT аутентификация
    JWT_SECRET: str = "your-super-secret-jwt-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    
    # CORS - ИСПРАВЛЕНО!
    ALLOWED_ORIGINS: str = "http://localhost:3000,http://localhost:5173,http://localhost:8080"
    
    @property
    def allowed_origins_list(self) -> List[str]:
        """Преобразует строку CORS origins в список"""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]
    
    # MinIO / S3 хранилище
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: str = "minio_admin"
    MINIO_SECRET_KEY: str = "minio_pass_2025"
    MINIO_BUCKET: str = "customs-files"
    MINIO_SECURE: bool = False
    
    MAX_FILE_SIZE_MB: int = 20
    ALLOWED_FILE_EXTENSIONS: List[str] = [".pdf", ".jpg", ".jpeg", ".png", ".doc", ".docx", ".xls", ".xlsx"]
    
    # Пагинация
    DEFAULT_PAGE_SIZE: int = 20
    MAX_PAGE_SIZE: int = 100
    
    # Логирование
    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"
    
    # Email (опционально)
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@customs.com"
    
    # Локализация
    DEFAULT_LANGUAGE: str = "ru"
    SUPPORTED_LANGUAGES: List[str] = ["ru", "uk", "en"]
    
    # Отчёты
    REPORTS_TEMP_DIR: str = "temp_reports"
    COMPANY_LOGO_PATH: str = "static/logo.png"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Получение настроек с кешированием"""
    return Settings()


settings = get_settings()