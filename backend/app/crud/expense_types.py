"""
CRUD операции для работы со справочником типов затрат
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.exc import IntegrityError
from uuid import UUID
from fastapi import HTTPException, status

from app.models.models import ExpenseType
from app.schemas.schemas import ExpenseTypeCreate, ExpenseTypeUpdate


# ====== Создание типа затрат ======

async def create_expense_type(
    db: AsyncSession,
    expense_type_data: ExpenseTypeCreate
) -> ExpenseType:
    """
    Создаёт новый тип затрат
    
    Args:
        db: Сессия БД
        expense_type_data: Данные для создания типа
        
    Returns:
        ExpenseType: Созданный тип затрат
        
    Raises:
        HTTPException: Если код уже существует
    """
    # Создаём объект типа затрат
    db_expense_type = ExpenseType(**expense_type_data.model_dump())
    
    try:
        db.add(db_expense_type)
        await db.commit()
        await db.refresh(db_expense_type)
        return db_expense_type
    except IntegrityError:
        # Код уже существует (unique constraint)
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Тип затрат с таким кодом уже существует"
        )


# ====== Получение типа затрат ======

async def get_expense_type_by_id(
    db: AsyncSession,
    expense_type_id: UUID
) -> Optional[ExpenseType]:
    """
    Получает тип затрат по ID
    
    Args:
        db: Сессия БД
        expense_type_id: ID типа затрат
        
    Returns:
        ExpenseType или None: Объект типа затрат
    """
    result = await db.execute(
        select(ExpenseType).where(ExpenseType.id == expense_type_id)
    )
    return result.scalar_one_or_none()


async def get_expense_type_by_code(
    db: AsyncSession,
    code: str
) -> Optional[ExpenseType]:
    """
    Получает тип затрат по коду
    
    Args:
        db: Сессия БД
        code: Код типа затрат
        
    Returns:
        ExpenseType или None: Объект типа затрат
    """
    result = await db.execute(
        select(ExpenseType).where(ExpenseType.code == code)
    )
    return result.scalar_one_or_none()


# ====== Список типов затрат ======

async def get_expense_types(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None
) -> tuple[List[ExpenseType], int]:
    """
    Получает список типов затрат
    
    Args:
        db: Сессия БД
        skip: Сколько записей пропустить
        limit: Максимальное количество записей
        is_active: Фильтр по активности
        
    Returns:
        tuple: (список типов затрат, общее количество)
    """
    # Базовый запрос
    query = select(ExpenseType)
    count_query = select(func.count()).select_from(ExpenseType)
    
    # Фильтр по активности
    if is_active is not None:
        query = query.where(ExpenseType.is_active == is_active)
        count_query = count_query.where(ExpenseType.is_active == is_active)
    
    # Сортировка по порядку и названию
    query = query.order_by(ExpenseType.sort_order, ExpenseType.name)
    
    # Пагинация
    query = query.offset(skip).limit(limit)
    
    # Выполняем запросы
    result = await db.execute(query)
    expense_types = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    return list(expense_types), total


async def get_active_expense_types(
    db: AsyncSession
) -> List[ExpenseType]:
    """
    Получает все активные типы затрат (без пагинации)
    Используется для выпадающих списков
    
    Args:
        db: Сессия БД
        
    Returns:
        List[ExpenseType]: Список активных типов затрат
    """
    result = await db.execute(
        select(ExpenseType)
        .where(ExpenseType.is_active == True)
        .order_by(ExpenseType.sort_order, ExpenseType.name)
    )
    return list(result.scalars().all())


# ====== Обновление типа затрат ======

async def update_expense_type(
    db: AsyncSession,
    expense_type_id: UUID,
    expense_type_data: ExpenseTypeUpdate
) -> Optional[ExpenseType]:
    """
    Обновляет данные типа затрат
    
    Args:
        db: Сессия БД
        expense_type_id: ID типа затрат
        expense_type_data: Данные для обновления
        
    Returns:
        ExpenseType или None: Обновлённый тип затрат
    """
    # Получаем тип затрат
    expense_type = await get_expense_type_by_id(db, expense_type_id)
    if not expense_type:
        return None
    
    # Обновляем только переданные поля
    update_data = expense_type_data.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(expense_type, field, value)
    
    await db.commit()
    await db.refresh(expense_type)
    
    return expense_type


# ====== Удаление типа затрат ======

async def delete_expense_type(
    db: AsyncSession,
    expense_type_id: UUID
) -> bool:
    """
    Удаляет тип затрат
    
    Args:
        db: Сессия БД
        expense_type_id: ID типа затрат
        
    Returns:
        bool: True если удаление успешно
        
    Note:
        Лучше деактивировать тип вместо удаления,
        чтобы сохранить историю
    """
    expense_type = await get_expense_type_by_id(db, expense_type_id)
    if not expense_type:
        return False
    
    await db.delete(expense_type)
    await db.commit()
    
    return True


# ====== Деактивация типа затрат ======

async def deactivate_expense_type(
    db: AsyncSession,
    expense_type_id: UUID
) -> Optional[ExpenseType]:
    """
    Деактивирует тип затрат (вместо удаления)
    
    Args:
        db: Сессия БД
        expense_type_id: ID типа затрат
        
    Returns:
        ExpenseType или None: Деактивированный тип
    """
    expense_type = await get_expense_type_by_id(db, expense_type_id)
    if not expense_type:
        return None
    
    expense_type.is_active = False
    await db.commit()
    await db.refresh(expense_type)
    
    return expense_type


async def activate_expense_type(
    db: AsyncSession,
    expense_type_id: UUID
) -> Optional[ExpenseType]:
    """
    Активирует тип затрат
    
    Args:
        db: Сессия БД
        expense_type_id: ID типа затрат
        
    Returns:
        ExpenseType или None: Активированный тип
    """
    expense_type = await get_expense_type_by_id(db, expense_type_id)
    if not expense_type:
        return None
    
    expense_type.is_active = True
    await db.commit()
    await db.refresh(expense_type)
    
    return expense_type