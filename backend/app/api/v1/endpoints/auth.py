"""
API endpoints для аутентификации
Логин, регистрация, обновление токенов
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import (
    authenticate_user,
    create_tokens_for_user,
    refresh_access_token,
    get_current_user,
    hash_password
)
from app.schemas.schemas import (
    LoginRequest,
    TokenResponse,
    RefreshTokenRequest,
    UserCreate,
    UserResponse,
    UserChangePassword
)
from app.crud.users import create_user, get_user_by_email, change_user_password
from app.models.models import User


# Создаём роутер для auth endpoints
router = APIRouter(prefix="/auth", tags=["Authentication"])


# ====== Регистрация нового пользователя ======

@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Регистрация пользователя",
    description="Создаёт нового пользователя в системе"
)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Регистрация нового пользователя
    
    - **email**: Email пользователя (уникальный)
    - **password**: Пароль (минимум 8 символов)
    - **full_name**: Полное имя (опционально)
    - **role**: Роль (по умолчанию user)
    """
    # Проверяем, не существует ли пользователь с таким email
    existing_user = await get_user_by_email(db, user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже существует"
        )
    
    # Создаём пользователя
    new_user = await create_user(db, user_data)
    
    return new_user


# ====== Логин (получение токенов) ======

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Вход в систему",
    description="Аутентификация по email и паролю, возвращает JWT токены"
)
async def login(
    credentials: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Вход в систему
    
    - **email**: Email пользователя
    - **password**: Пароль
    
    Возвращает:
    - **access_token**: JWT токен для доступа к API
    - **refresh_token**: JWT токен для обновления access token
    - **expires_in**: Время жизни access token в секундах
    """
    # Аутентифицируем пользователя
    user = await authenticate_user(
        credentials.email,
        credentials.password,
        db
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный email или пароль",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    # Создаём токены
    tokens = create_tokens_for_user(user)
    
    return tokens


# ====== Обновление токена ======

@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Обновление access token",
    description="Получает новый access token используя refresh token"
)
async def refresh_token(
    token_request: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Обновление токена
    
    - **refresh_token**: Refresh token, полученный при логине
    
    Возвращает новую пару токенов
    """
    # Обновляем токены
    tokens = await refresh_access_token(token_request.refresh_token, db)
    
    return tokens


# ====== Выход (опционально) ======

@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Выход из системы",
    description="Выход пользователя (на клиенте нужно удалить токены)"
)
async def logout(
    current_user: User = Depends(get_current_user)
):
    """
    Выход из системы
    
    JWT токены stateless, поэтому сервер просто подтверждает выход.
    На клиенте нужно удалить сохранённые токены.
    
    Для реализации блэклиста токенов можно добавить таблицу revoked_tokens.
    """
    # В JWT токены нельзя "отозвать" на сервере без дополнительной логики
    # Клиент должен удалить токены из localStorage/cookies
    
    # Здесь можно добавить логику записи токена в blacklist
    # или обновления last_logout_at в таблице users
    
    return {"message": "Успешный выход"}


# ====== Получение информации о текущем пользователе ======

@router.get(
    "/me",
    response_model=UserResponse,
    summary="Информация о текущем пользователе",
    description="Возвращает данные авторизованного пользователя"
)
async def get_me(
    current_user: User = Depends(get_current_user)
):
    """
    Получить информацию о себе
    
    Требует JWT токен в заголовке Authorization: Bearer <token>
    """
    return current_user


# ====== Смена пароля ======

@router.post(
    "/change-password",
    status_code=status.HTTP_200_OK,
    summary="Смена пароля",
    description="Позволяет пользователю сменить свой пароль"
)
async def change_password(
    password_data: UserChangePassword,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Смена пароля
    
    - **old_password**: Текущий пароль
    - **new_password**: Новый пароль (минимум 8 символов)
    """
    from app.core.security import verify_password
    
    # Проверяем старый пароль
    if not verify_password(password_data.old_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный текущий пароль"
        )
    
    # Меняем пароль
    await change_user_password(db, current_user.id, password_data.new_password)
    
    return {"message": "Пароль успешно изменён"}


# ====== Восстановление пароля (опционально) ======

@router.post(
    "/forgot-password",
    status_code=status.HTTP_200_OK,
    summary="Запрос восстановления пароля",
    description="Отправляет email с ссылкой для восстановления пароля"
)
async def forgot_password(
    email: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Восстановление пароля
    
    - **email**: Email пользователя
    
    Отправляет email со ссылкой для восстановления.
    Для полноценной реализации нужно настроить SMTP и создать токены восстановления.
    """
    # Проверяем существование пользователя
    user = await get_user_by_email(db, email)
    
    # Из соображений безопасности всегда возвращаем успех,
    # чтобы не раскрывать наличие email в системе
    if not user:
        return {"message": "Если email существует, на него отправлена инструкция"}
    
    # TODO: Реализовать отправку email с токеном восстановления
    # 1. Создать временный токен (с expiry)
    # 2. Сохранить токен в БД или закодировать в JWT
    # 3. Отправить email с ссылкой вида: /reset-password?token=...
    
    return {"message": "Если email существует, на него отправлена инструкция"}


@router.post(
    "/reset-password",
    status_code=status.HTTP_200_OK,
    summary="Сброс пароля",
    description="Устанавливает новый пароль по токену восстановления"
)
async def reset_password(
    token: str,
    new_password: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Сброс пароля по токену
    
    - **token**: Токен восстановления из email
    - **new_password**: Новый пароль
    
    TODO: Реализовать проверку токена и установку нового пароля
    """
    # TODO: Реализовать логику:
    # 1. Проверить валидность токена
    # 2. Найти пользователя по токену
    # 3. Установить новый пароль
    # 4. Инвалидировать токен
    
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Восстановление пароля пока не реализовано"
    )