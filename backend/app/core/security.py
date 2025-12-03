"""
Утилиты для безопасности:
- Хеширование паролей
- Создание и проверка JWT токенов
- Получение текущего пользователя
"""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.core.config import settings
from app.core.database import get_db
from app.models.models import User, UserRole


# ====== Хеширование паролей ======

# Контекст для работы с паролями (bcrypt)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    Хеширует пароль с использованием bcrypt
    
    Args:
        password: Открытый пароль
        
    Returns:
        str: Хешированный пароль
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Проверяет соответствие открытого пароля и хеша
    
    Args:
        plain_password: Открытый пароль
        hashed_password: Хешированный пароль из БД
        
    Returns:
        bool: True если пароль верный
    """
    return pwd_context.verify(plain_password, hashed_password)


# ====== JWT токены ======

# HTTP Bearer схема для получения токена из заголовка Authorization
security = HTTPBearer()


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Создаёт JWT access token
    
    Args:
        data: Данные для кодирования в токен (обычно user_id, role)
        expires_delta: Время жизни токена (по умолчанию из настроек)
        
    Returns:
        str: JWT токен
    """
    # Копируем данные, чтобы не изменить оригинал
    to_encode = data.copy()
    
    # Устанавливаем срок действия
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    
    # Добавляем exp (expiration) claim
    to_encode.update({"exp": expire})
    
    # Кодируем токен
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.JWT_SECRET, 
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt


def create_refresh_token(data: dict) -> str:
    """
    Создаёт JWT refresh token (с более длинным сроком действия)
    
    Args:
        data: Данные для кодирования
        
    Returns:
        str: JWT refresh token
    """
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.JWT_SECRET,
        algorithm=settings.JWT_ALGORITHM
    )
    
    return encoded_jwt


def decode_token(token: str) -> dict:
    """
    Декодирует и проверяет JWT токен
    
    Args:
        token: JWT токен
        
    Returns:
        dict: Данные из токена (payload)
        
    Raises:
        HTTPException: Если токен невалидный или истёк
    """
    try:
        # Декодируем токен
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM]
        )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный токен аутентификации",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ====== Зависимости для FastAPI ======

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Dependency для получения текущего пользователя из JWT токена
    
    Использование:
        @app.get("/me")
        async def get_me(current_user: User = Depends(get_current_user)):
            return current_user
    
    Args:
        credentials: HTTP Bearer credentials (токен из заголовка)
        db: Сессия базы данных
        
    Returns:
        User: Объект пользователя из БД
        
    Raises:
        HTTPException: Если токен невалидный или пользователь не найден
    """
    # Получаем токен из заголовка Authorization: Bearer <token>
    token = credentials.credentials
    
    # Декодируем токен
    payload = decode_token(token)
    
    # Получаем user_id из payload
    user_id_str: str = payload.get("sub")
    if user_id_str is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный токен: отсутствует user_id"
        )
    
    # Преобразуем в UUID
    try:
        user_id = UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный формат user_id"
        )
    
    # Ищем пользователя в БД
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден"
        )
    
    # Проверяем, что аккаунт активен
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Аккаунт деактивирован"
        )
    
    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Проверяет, что пользователь активен
    
    Args:
        current_user: Текущий пользователь
        
    Returns:
        User: Активный пользователь
        
    Raises:
        HTTPException: Если пользователь неактивен
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неактивный пользователь"
        )
    return current_user


def require_role(allowed_roles: list[UserRole]):
    """
    Фабрика зависимостей для проверки роли пользователя
    
    Использование:
        @app.delete("/users/{user_id}")
        async def delete_user(
            user_id: UUID,
            current_user: User = Depends(require_role([UserRole.ADMIN]))
        ):
            # Только админ может удалять пользователей
            ...
    
    Args:
        allowed_roles: Список разрешённых ролей
        
    Returns:
        Dependency функция
    """
    async def role_checker(current_user: User = Depends(get_current_user)) -> User:
        """
        Проверяет роль текущего пользователя
        
        Args:
            current_user: Текущий пользователь
            
        Returns:
            User: Пользователь с разрешённой ролью
            
        Raises:
            HTTPException: Если роль не разрешена
        """
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Недостаточно прав. Требуется роль: {', '.join([r.value for r in allowed_roles])}"
            )
        return current_user
    
    return role_checker


async def get_admin_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """
    Dependency для получения пользователя с ролью admin
    
    Args:
        current_user: Текущий пользователь
        
    Returns:
        User: Пользователь-администратор
        
    Raises:
        HTTPException: Если пользователь не админ
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Требуются права администратора"
        )
    return current_user


# ====== Проверка владельца ресурса ======

def check_owner_or_admin(resource_owner_id: UUID, current_user: User) -> bool:
    """
    Проверяет, является ли пользователь владельцем ресурса или админом
    
    Args:
        resource_owner_id: ID владельца ресурса
        current_user: Текущий пользователь
        
    Returns:
        bool: True если пользователь владелец или админ
    """
    return (
        current_user.id == resource_owner_id or 
        current_user.role == UserRole.ADMIN
    )


def ensure_owner_or_admin(resource_owner_id: UUID, current_user: User) -> None:
    """
    Проверяет права на ресурс, выбрасывает исключение если нет прав
    
    Args:
        resource_owner_id: ID владельца ресурса
        current_user: Текущий пользователь
        
    Raises:
        HTTPException: Если пользователь не владелец и не админ
    """
    if not check_owner_or_admin(resource_owner_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="У вас нет прав на этот ресурс"
        )


# ====== Аутентификация пользователя ======

async def authenticate_user(
    email: str, 
    password: str, 
    db: AsyncSession
) -> Optional[User]:
    """
    Аутентифицирует пользователя по email и паролю
    
    Args:
        email: Email пользователя
        password: Пароль (открытый текст)
        db: Сессия базы данных
        
    Returns:
        User или None: Объект пользователя если аутентификация успешна
    """
    # Ищем пользователя по email
    result = await db.execute(
        select(User).where(User.email == email)
    )
    user = result.scalar_one_or_none()
    
    # Если пользователь не найден
    if not user:
        return None
    
    # Проверяем пароль
    if not verify_password(password, user.password_hash):
        return None
    
    # Проверяем активность аккаунта
    if not user.is_active:
        return None
    
    return user


# ====== Создание токенов для пользователя ======

def create_tokens_for_user(user: User) -> dict:
    """
    Создаёт access и refresh токены для пользователя
    
    Args:
        user: Объект пользователя
        
    Returns:
        dict: Словарь с access_token, refresh_token, expires_in
    """
    # Данные для токена
    token_data = {
        "sub": str(user.id),  # subject - ID пользователя
        "email": user.email,
        "role": user.role.value
    }
    
    # Создаём токены
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token({"sub": str(user.id)})
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60  # в секундах
    }


# ====== Обновление токена ======

async def refresh_access_token(
    refresh_token: str,
    db: AsyncSession
) -> dict:
    """
    Обновляет access token используя refresh token
    
    Args:
        refresh_token: Refresh token
        db: Сессия БД
        
    Returns:
        dict: Новые токены
        
    Raises:
        HTTPException: Если refresh token невалидный
    """
    # Декодируем refresh token
    payload = decode_token(refresh_token)
    
    # Проверяем тип токена
    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный refresh token"
        )
    
    # Получаем user_id
    user_id_str = payload.get("sub")
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный refresh token"
        )
    
    # Находим пользователя
    try:
        user_id = UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Невалидный формат user_id"
        )
    
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден или неактивен"
        )
    
    # Создаём новые токены
    return create_tokens_for_user(user)