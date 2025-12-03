# Customs Management System 🚚

Система управления перевозками и таможенными операциями.

## 📋 Описание

Веб-приложение для учёта:
- Транспортных средств (фуры)
- Таможенных деклараций
- Затрат по декларациям
- Генерации отчётов

## 🛠 Технологический стек

**Backend:**
- Python 3.11+
- FastAPI - современный async web framework
- SQLAlchemy 2.0 - ORM для работы с БД
- PostgreSQL 15+ - реляционная база данных
- Alembic - миграции БД
- JWT - аутентификация
- MinIO - хранение файлов (S3-совместимое)

**Frontend:** (в разработке)
- React + Vite
- Material-UI
- React Query
- Axios

## 📁 Структура проекта

```
customs-system/
├── backend/                  # Backend приложение
│   ├── app/
│   │   ├── api/             # API endpoints
│   │   │   └── v1/
│   │   │       └── endpoints/
│   │   │           ├── auth.py
│   │   │           ├── users.py
│   │   │           ├── trucks.py
│   │   │           └── ...
│   │   ├── core/            # Конфигурация и утилиты
│   │   │   ├── config.py
│   │   │   ├── database.py
│   │   │   └── security.py
│   │   ├── crud/            # CRUD операции
│   │   ├── models/          # SQLAlchemy модели
│   │   ├── schemas/         # Pydantic схемы
│   │   └── main.py          # Главный файл
│   ├── alembic/             # Миграции БД
│   ├── logs/                # Логи приложения
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                 # Frontend приложение
├── docker-compose.yml        # Оркестрация контейнеров
└── README.md
```

## 🚀 Быстрый старт

### Требования

- Docker и Docker Compose
- Python 3.11+ (для разработки без Docker)
- PostgreSQL 15+ (для разработки без Docker)

### Запуск с Docker

1. **Клонируйте репозиторий:**
```bash
git clone <repository-url>
cd customs-system
```

2. **Создайте файл .env:**
```bash
cp .env.example .env
# Отредактируйте .env при необходимости
```

3. **Запустите контейнеры:**
```bash
docker-compose up -d
```

4. **Примените миграции:**
```bash
docker-compose exec backend alembic upgrade head
```

5. **Создайте первого администратора (опционально):**
```bash
docker-compose exec backend python scripts/create_admin.py
```

6. **Откройте в браузере:**
- API документация (Swagger): http://localhost:8000/docs
- ReDoc документация: http://localhost:8000/redoc
- MinIO Console: http://localhost:9001

### Запуск без Docker (разработка)

1. **Установите PostgreSQL и MinIO**

2. **Создайте виртуальное окружение:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
```

3. **Установите зависимости:**
```bash
pip install -r requirements.txt
```

4. **Создайте .env файл:**
```bash
cp .env.example .env
# Настройте DATABASE_URL и другие параметры
```

5. **Примените миграции:**
```bash
alembic upgrade head
```

6. **Запустите сервер:**
```bash
uvicorn app.main:app --reload
```

## 🔑 API Аутентификация

### Регистрация

```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123",
    "full_name": "Иван Иванов"
  }'
```

### Логин

```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123"
  }'
```

Ответ:
```json
{
  "access_token": "eyJhbGc...",
  "refresh_token": "eyJhbGc...",
  "token_type": "bearer",
  "expires_in": 1800
}
```

### Использование токена

```bash
curl -X GET "http://localhost:8000/api/v1/auth/me" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

## 📊 Работа с БД

### Создание новой миграции

```bash
# Автоматическая генерация миграции
alembic revision --autogenerate -m "описание изменений"

# Ручное создание миграции
alembic revision -m "описание изменений"
```

### Применение миграций

```bash
# Применить все миграции
alembic upgrade head

# Применить конкретную миграцию
alembic upgrade <revision_id>

# Откатить одну миграцию
alembic downgrade -1

# Откатить все миграции
alembic downgrade base
```

### Просмотр истории миграций

```bash
alembic history
alembic current
```

## 🧪 Тестирование

```bash
# Запуск всех тестов
pytest

# Запуск с coverage
pytest --cov=app tests/

# Запуск конкретного теста
pytest tests/test_auth.py -v
```

## 📝 Основные endpoints

### Аутентификация
- `POST /api/v1/auth/register` - Регистрация
- `POST /api/v1/auth/login` - Вход
- `POST /api/v1/auth/refresh` - Обновление токена
- `GET /api/v1/auth/me` - Текущий пользователь

### Пользователи (admin only)
- `GET /api/v1/users` - Список пользователей
- `GET /api/v1/users/{id}` - Получить пользователя
- `POST /api/v1/users` - Создать пользователя
- `PATCH /api/v1/users/{id}` - Обновить пользователя
- `DELETE /api/v1/users/{id}` - Удалить пользователя

### Фуры
- `GET /api/v1/trucks` - Список фур
- `POST /api/v1/trucks` - Создать фуру
- `GET /api/v1/trucks/{id}` - Получить фуру
- `PATCH /api/v1/trucks/{id}` - Обновить фуру
- `DELETE /api/v1/trucks/{id}` - Удалить фуру

### Декларации
- `GET /api/v1/declarations` - Список деклараций
- `POST /api/v1/declarations` - Создать декларацию
- `GET /api/v1/declarations/{id}` - Получить декларацию
- `PATCH /api/v1/declarations/{id}` - Обновить декларацию
- `DELETE /api/v1/declarations/{id}` - Удалить декларацию

### Затраты
- `GET /api/v1/expenses` - Список затрат
- `POST /api/v1/expenses` - Создать затрату
- `GET /api/v1/expenses/{id}` - Получить затрату
- `PATCH /api/v1/expenses/{id}` - Обновить затрату
- `DELETE /api/v1/expenses/{id}` - Удалить затрату

### Отчёты
- `GET /api/v1/reports/truck/{id}` - Отчёт по фуре
- `GET /api/v1/reports/declaration/{id}` - Отчёт по декларации
- `GET /api/v1/reports/period` - Отчёт за период
- `POST /api/v1/reports/export` - Экспорт в XLSX/PDF

## 🔒 Роли и права доступа

### Admin
- Полный доступ ко всем ресурсам
- Управление пользователями
- Настройка справочников

### User
- Создание/редактирование своих фур и деклараций
- Просмотр только своих данных
- Генерация отчётов по своим данным

### Viewer
- Только просмотр данных
- Без прав на изменение

## 🐛 Отладка

### Логи приложения

```bash
# Просмотр логов Docker контейнера
docker-compose logs -f backend

# Логи находятся также в файле
tail -f backend/logs/app.log
```

### Подключение к БД

```bash
# Через Docker
docker-compose exec db psql -U customs_user -d customs_app

# Напрямую
psql -h localhost -U customs_user -d customs_app
```

### MinIO консоль

Откройте http://localhost:9001
- Login: minio_admin
- Password: minio_pass_2025

## 📦 Продакшен деплой

### Рекомендации

1. **Измените секретные ключи:**
   - JWT_SECRET - используйте `openssl rand -hex 32`
   - Пароли БД и MinIO

2. **Используйте HTTPS:**
   - Настройте Nginx с SSL сертификатом
   - Или используйте Traefik/Caddy

3. **Настройте gunicorn:**
```bash
gunicorn app.main:app \
  --workers 4 \
  --worker-class uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8000 \
  --access-logfile - \
  --error-logfile -
```

4. **Настройте резервное копирование БД:**
```bash
# Ежедневный бэкап
0 2 * * * docker-compose exec db pg_dump -U customs_user customs_app > backup_$(date +\%Y\%m\%d).sql
```

5. **Мониторинг:**
   - Sentry для отслеживания ошибок
   - Prometheus + Grafana для метрик
   - ELK Stack для логов

## 🤝 Разработка

### Соглашения о коде

- Используйте `black` для форматирования
- `flake8` для линтинга
- Type hints везде где возможно
- Docstrings для всех функций

### Pre-commit hooks

```bash
pip install pre-commit
pre-commit install
```

## 📄 Лицензия

MIT License

## 👥 Авторы

- Ваше имя - разработчик

## 📞 Поддержка

Для вопросов и предложений создавайте Issues в репозитории.