"""
CRUD операции для работы с пользователями
Create, Read, Update, Delete
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError
from uuid import UUID
from fastapi import HTTPException, status

from app.models.models import User, UserRole
from app.schemas.schemas import UserCreate, UserUpdate
from app.core.security import hash_password


# ====== Создание пользователя ======

async def create_user(
    db: AsyncSession,
    user_data: UserCreate
) -> User:
    """
    Создаёт нового пользователя
    
    Args:
        db: Сессия БД
        user_data: Данные для создания пользователя
        
    Returns:
        User: Созданный пользователь
        
    Raises:
        HTTPException: Если email уже занят
    """
    # Хешируем пароль
    hashed_password = hash_password(user_data.password)
    
    # Создаём объект пользователя
    db_user = User(
        email=user_data.email,
        password_hash=hashed_password,
        full_name=user_data.full_name,
        role=user_data.role
    )
    
    try:
        # Добавляем в БД
        db.add(db_user)
        await db.commit()
        await db.refresh(db_user)
        return db_user
    except IntegrityError:
        # Email уже существует (unique constraint)
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь с таким email уже существует"
        )


# ====== Получение пользователя ======

async def get_user_by_id(
    db: AsyncSession,
    user_id: UUID
) -> Optional[User]:
    """
    Получает пользователя по ID
    
    Args:
        db: Сессия БД
        user_id: ID пользователя
        
    Returns:
        User или None: Объект пользователя
    """
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    return result.scalar_one_or_none()


async def get_user_by_email(
    db: AsyncSession,
    email: str
) -> Optional[User]:
    """
    Получает пользователя по email
    
    Args:
        db: Сессия БД
        email: Email пользователя
        
    Returns:
        User или None: Объект пользователя
    """
    result = await db.execute(
        select(User).where(User.email == email)
    )
    return result.scalar_one_or_none()


# ====== Список пользователей ======

async def get_users(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 20,
    search: Optional[str] = None,
    role: Optional[UserRole] = None,
    is_active: Optional[bool] = None
) -> tuple[List[User], int]:
    """
    Получает список пользователей с фильтрами и пагинацией
    
    Args:
        db: Сессия БД
        skip: Сколько записей пропустить (offset)
        limit: Максимальное количество записей
        search: Поисковый запрос (по email и full_name)
        role: Фильтр по роли
        is_active: Фильтр по активности
        
    Returns:
        tuple: (список пользователей, общее количество)
    """
    # Базовый запрос
    query = select(User)
    count_query = select(func.count()).select_from(User)
    
    # Фильтры
    filters = []
    
    # Поиск по email или имени
    if search:
        search_filter = or_(
            User.email.ilike(f"%{search}%"),
            User.full_name.ilike(f"%{search}%")
        )
        filters.append(search_filter)
    
    # Фильтр по роли
    if role:
        filters.append(User.role == role)
    
    # Фильтр по активности
    if is_active is not None:
        filters.append(User.is_active == is_active)
    
    # Применяем фильтры
    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)
    
    # Сортировка по дате создания (новые сначала)
    query = query.order_by(User.created_at.desc())
    
    # Пагинация
    query = query.offset(skip).limit(limit)
    
    # Выполняем запросы
    result = await db.execute(query)
    users = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    return list(users), total


# ====== Обновление пользователя ======

async def update_user(
    db: AsyncSession,
    user_id: UUID,
    user_data: UserUpdate
) -> Optional[User]:
    """
    Обновляет данные пользователя
    
    Args:
        db: Сессия БД
        user_id: ID пользователя
        user_data: Данные для обновления
        
    Returns:
        User или None: Обновлённый пользователь
        
    Raises:
        HTTPException: Если email уже занят другим пользователем
    """
    # Получаем пользователя
    user = await get_user_by_id(db, user_id)
    if not user:
        return None
    
    # Обновляем только переданные поля
    update_data = user_data.model_dump(exclude_unset=True)
    
    # Проверяем уникальность email при изменении
    if "email" in update_data and update_data["email"] != user.email:
        existing_user = await get_user_by_email(db, update_data["email"])
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email уже используется другим пользователем"
            )
    
    # Применяем изменения
    for field, value in update_data.items():
        setattr(user, field, value)
    
    try:
        await db.commit()
        await db.refresh(user)
        return user
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ошибка обновления пользователя"
        )


# ====== Смена пароля ======

async def change_user_password(
    db: AsyncSession,
    user_id: UUID,
    new_password: str
) -> Optional[User]:
    """
    Меняет пароль пользователя
    
    Args:
        db: Сессия БД
        user_id: ID пользователя
        new_password: Новый пароль (открытый текст)
        
    Returns:
        User или None: Пользователь с обновлённым паролем
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        return None
    
    # Хешируем новый пароль
    user.password_hash = hash_password(new_password)
    
    await db.commit()
    await db.refresh(user)
    return user


# ====== Удаление пользователя ======

async def delete_user(
    db: AsyncSession,
    user_id: UUID
) -> bool:
    """
    Удаляет пользователя
    
    Args:
        db: Сессия БД
        user_id: ID пользователя
        
    Returns:
        bool: True если удаление успешно
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        return False
    
    await db.delete(user)
    await db.commit()
    return True


# ====== Деактивация пользователя ======

async def deactivate_user(
    db: AsyncSession,
    user_id: UUID
) -> Optional[User]:
    """
    Деактивирует пользователя (не удаляет, просто is_active=False)
    
    Args:
        db: Сессия БД
        user_id: ID пользователя
        
    Returns:
        User или None: Деактивированный пользователь
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        return None
    
    user.is_active = False
    await db.commit()
    await db.refresh(user)
    return user


async def activate_user(
    db: AsyncSession,
    user_id: UUID
) -> Optional[User]:
    """
    Активирует пользователя
    
    Args:
        db: Сессия БД
        user_id: ID пользователя
        
    Returns:
        User или None: Активированный пользователь
    """
    user = await get_user_by_id(db, user_id)
    if not user:
        return None
    
    user.is_active = True
    await db.commit()
    await db.refresh(user)
    return user