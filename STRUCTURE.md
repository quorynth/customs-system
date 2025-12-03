# 📁 Структура проекта Customs Management System

```
customs-system/
│
├── 📄 README.md                          # Основная документация
├── 📄 .env.example                       # Пример переменных окружения
├── 📄 .gitignore                         # Git ignore файл
├── 📄 docker-compose.yml                 # Оркестрация Docker контейнеров
│
├── 📂 backend/                           # Backend приложение (FastAPI)
│   │
│   ├── 📄 Dockerfile                     # Docker образ для backend
│   ├── 📄 requirements.txt               # Python зависимости
│   ├── 📄 .env                           # Переменные окружения (не в git)
│   ├── 📄 alembic.ini                    # Конфигурация Alembic
│   │
│   ├── 📂 app/                           # Основной код приложения
│   │   │
│   │   ├── 📄 __init__.py
│   │   ├── 📄 main.py                    # Главный файл FastAPI приложения
│   │   │
│   │   ├── 📂 api/                       # API endpoints
│   │   │   ├── 📄 __init__.py
│   │   │   └── 📂 v1/                    # API версии 1
│   │   │       ├── 📄 __init__.py
│   │   │       └── 📂 endpoints/         # Все endpoints
│   │   │           ├── 📄 __init__.py
│   │   │           ├── 📄 auth.py        # ✅ Аутентификация (login, register)
│   │   │           ├── 📄 users.py       # 🔨 Управление пользователями
│   │   │           ├── 📄 trucks.py      # 🔨 CRUD для фур
│   │   │           ├── 📄 declarations.py # 🔨 CRUD для деклараций
│   │   │           ├── 📄 expenses.py    # 🔨 CRUD для затрат
│   │   │           ├── 📄 expense_types.py # 🔨 Справочник типов затрат
│   │   │           ├── 📄 attachments.py # 🔨 Работа с файлами
│   │   │           └── 📄 reports.py     # 🔨 Генерация отчётов
│   │   │
│   │   ├── 📂 core/                      # Ядро приложения
│   │   │   ├── 📄 __init__.py
│   │   │   ├── 📄 config.py              # ✅ Конфигурация (settings)
│   │   │   ├── 📄 database.py            # ✅ Подключение к БД
│   │   │   ├── 📄 security.py            # ✅ JWT, хеширование паролей
│   │   │   └── 📄 logger.py              # 🔨 Настройка логирования
│   │   │
│   │   ├── 📂 crud/                      # CRUD операции
│   │   │   ├── 📄 __init__.py
│   │   │   ├── 📄 users.py               # ✅ CRUD для пользователей
│   │   │   ├── 📄 trucks.py              # 🔨 CRUD для фур
│   │   │   ├── 📄 declarations.py        # 🔨 CRUD для деклараций
│   │   │   ├── 📄 expenses.py            # 🔨 CRUD для затрат
│   │   │   └── 📄 expense_types.py       # 🔨 CRUD для типов затрат
│   │   │
│   │   ├── 📂 models/                    # SQLAlchemy модели (таблицы БД)
│   │   │   ├── 📄 __init__.py
│   │   │   └── 📄 models.py              # ✅ Все модели БД
│   │   │
│   │   ├── 📂 schemas/                   # Pydantic схемы (валидация)
│   │   │   ├── 📄 __init__.py
│   │   │   └── 📄 schemas.py             # ✅ Все Pydantic схемы
│   │   │
│   │   ├── 📂 services/                  # Бизнес-логика
│   │   │   ├── 📄 __init__.py
│   │   │   ├── 📄 storage.py             # 🔨 Работа с MinIO/S3
│   │   │   ├── 📄 reports.py             #