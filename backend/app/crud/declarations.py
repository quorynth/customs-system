"""
CRUD операции для работы с таможенными декларациями
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload, joinedload
from uuid import UUID
from datetime import date

from app.models.models import Declaration, Truck, User, UserRole
from app.schemas.schemas import DeclarationCreate, DeclarationUpdate


# ====== Создание декларации ======

async def create_declaration(
    db: AsyncSession,
    declaration_data: DeclarationCreate,
    user: User
) -> Optional[Declaration]:
    """
    Создаёт новую декларацию
    
    Args:
        db: Сессия БД
        declaration_data: Данные для создания декларации
        user: Текущий пользователь
        
    Returns:
        Declaration или None: Созданная декларация
    """
    # Проверяем, что фура существует и пользователь имеет к ней доступ
    result = await db.execute(
        select(Truck).where(Truck.id == declaration_data.truck_id)
    )
    truck = result.scalar_one_or_none()
    
    if not truck:
        return None
    
    # Проверяем права доступа
    if user.role != UserRole.ADMIN and truck.owner_id != user.id:
        return None
    
    # Создаём декларацию
    db_declaration = Declaration(**declaration_data.model_dump())
    
    db.add(db_declaration)
    await db.commit()
    await db.refresh(db_declaration)
    
    return db_declaration


# ====== Получение декларации ======

async def get_declaration_by_id(
    db: AsyncSession,
    declaration_id: UUID,
    user: Optional[User] = None
) -> Optional[Declaration]:
    """
    Получает декларацию по ID с проверкой прав доступа
    
    Args:
        db: Сессия БД
        declaration_id: ID декларации
        user: Текущий пользователь
        
    Returns:
        Declaration или None: Объект декларации
    """
    query = select(Declaration).where(Declaration.id == declaration_id)
    
    # Если указан пользователь и он не админ, проверяем владельца фуры
    if user and user.role != UserRole.ADMIN:
        query = query.join(Truck).where(Truck.owner_id == user.id)
    
    result = await db.execute(query)
    return result.scalar_one_or_none()


async def get_declaration_with_expenses(
    db: AsyncSession,
    declaration_id: UUID,
    user: Optional[User] = None
) -> Optional[Declaration]:
    """
    Получает декларацию вместе со всеми затратами
    
    Args:
        db: Сессия БД
        declaration_id: ID декларации
        user: Текущий пользователь
        
    Returns:
        Declaration или None: Декларация с затратами
    """
    query = select(Declaration).options(
        selectinload(Declaration.expenses).selectinload(Expense.expense_type),
        joinedload(Declaration.truck)
    ).where(Declaration.id == declaration_id)
    
    # Проверка прав доступа
    if user and user.role != UserRole.ADMIN:
        query = query.join(Truck).where(Truck.owner_id == user.id)
    
    result = await db.execute(query)
    return result.scalar_one_or_none()


# ====== Список деклараций ======

async def get_declarations(
    db: AsyncSession,
    user: User,
    skip: int = 0,
    limit: int = 20,
    truck_id: Optional[UUID] = None,
    search: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    customs_office: Optional[str] = None
) -> tuple[List[Declaration], int]:
    """
    Получает список деклараций с фильтрами и пагинацией
    
    Args:
        db: Сессия БД
        user: Текущий пользователь
        skip: Сколько записей пропустить
        limit: Максимальное количество записей
        truck_id: Фильтр по фуре
        search: Поисковый запрос (по номеру декларации)
        from_date: Фильтр по дате (от)
        to_date: Фильтр по дате (до)
        customs_office: Фильтр по таможне
        
    Returns:
        tuple: (список деклараций, общее количество)
    """
    # Базовый запрос с join к Truck для проверки прав
    query = select(Declaration).join(Truck)
    count_query = select(func.count()).select_from(Declaration).join(Truck)
    
    # Фильтры
    filters = []
    
    # Если пользователь не админ, показываем только декларации его фур
    if user.role != UserRole.ADMIN:
        filters.append(Truck.owner_id == user.id)
    
    # Фильтр по фуре
    if truck_id:
        filters.append(Declaration.truck_id == truck_id)
    
    # Поиск по номеру декларации
    if search:
        filters.append(Declaration.declaration_number.ilike(f"%{search}%"))
    
    # Фильтр по дате декларации
    if from_date:
        filters.append(Declaration.declaration_date >= from_date)
    if to_date:
        filters.append(Declaration.declaration_date <= to_date)
    
    # Фильтр по таможне
    if customs_office:
        filters.append(Declaration.customs_office.ilike(f"%{customs_office}%"))
    
    # Применяем фильтры
    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))
    
    # Сортировка по дате (новые сначала)
    query = query.order_by(
        Declaration.declaration_date.desc().nullslast(),
        Declaration.created_at.desc()
    )
    
    # Пагинация
    query = query.offset(skip).limit(limit)
    
    # Выполняем запросы
    result = await db.execute(query)
    declarations = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    return list(declarations), total


# ====== Обновление декларации ======

async def update_declaration(
    db: AsyncSession,
    declaration_id: UUID,
    declaration_data: DeclarationUpdate,
    user: User
) -> Optional[Declaration]:
    """
    Обновляет данные декларации
    
    Args:
        db: Сессия БД
        declaration_id: ID декларации
        declaration_data: Данные для обновления
        user: Текущий пользователь
        
    Returns:
        Declaration или None: Обновлённая декларация
    """
    # Получаем декларацию с проверкой прав
    declaration = await get_declaration_by_id(db, declaration_id, user)
    if not declaration:
        return None
    
    # Обновляем только переданные поля
    update_data = declaration_data.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(declaration, field, value)
    
    await db.commit()
    await db.refresh(declaration)
    
    return declaration


# ====== Удаление декларации ======

async def delete_declaration(
    db: AsyncSession,
    declaration_id: UUID,
    user: User
) -> bool:
    """
    Удаляет декларацию
    
    Args:
        db: Сессия БД
        declaration_id: ID декларации
        user: Текущий пользователь
        
    Returns:
        bool: True если удаление успешно
    """
    # Получаем декларацию с проверкой прав
    declaration = await get_declaration_by_id(db, declaration_id, user)
    if not declaration:
        return False
    
    await db.delete(declaration)
    await db.commit()
    
    return True


# ====== Получение деклараций по фуре ======

async def get_declarations_by_truck(
    db: AsyncSession,
    truck_id: UUID,
    user: User
) -> List[Declaration]:
    """
    Получает все декларации для конкретной фуры
    
    Args:
        db: Сессия БД
        truck_id: ID фуры
        user: Текущий пользователь
        
    Returns:
        List[Declaration]: Список деклараций
    """
    query = select(Declaration).join(Truck).where(Declaration.truck_id == truck_id)
    
    # Проверка прав доступа
    if user.role != UserRole.ADMIN:
        query = query.where(Truck.owner_id == user.id)
    
    query = query.order_by(Declaration.declaration_date.desc())
    
    result = await db.execute(query)
    return list(result.scalars().all())


# Импортируем Expense здесь, чтобы избежать циклических импортов
from app.models.models import Expense