"""
CRUD операции для работы с затратами
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload, joinedload
from uuid import UUID
from datetime import date
from decimal import Decimal

from app.models.models import Expense, Declaration, Truck, User, UserRole, ExpenseType
from app.schemas.schemas import ExpenseCreate, ExpenseUpdate


# ====== Создание затраты ======

async def create_expense(
    db: AsyncSession,
    expense_data: ExpenseCreate,
    user: User
) -> Optional[Expense]:
    """
    Создаёт новую затрату
    
    Args:
        db: Сессия БД
        expense_data: Данные для создания затраты
        user: Текущий пользователь
        
    Returns:
        Expense или None: Созданная затрата
    """
    # Проверяем, что декларация существует и пользователь имеет к ней доступ
    result = await db.execute(
        select(Declaration)
        .join(Truck)
        .where(Declaration.id == expense_data.declaration_id)
    )
    declaration = result.scalar_one_or_none()
    
    if not declaration:
        return None
    
    # Проверяем права доступа через фуру
    result_truck = await db.execute(
        select(Truck).where(Truck.id == declaration.truck_id)
    )
    truck = result_truck.scalar_one_or_none()
    
    if not truck:
        return None
    
    if user.role != UserRole.ADMIN and truck.owner_id != user.id:
        return None
    
    # Создаём затрату
    db_expense = Expense(
        **expense_data.model_dump(),
        created_by=user.id
    )
    
    db.add(db_expense)
    await db.commit()
    await db.refresh(db_expense)
    
    # Загружаем связанный expense_type
    await db.refresh(db_expense, ['expense_type'])
    
    return db_expense


# ====== Получение затраты ======

async def get_expense_by_id(
    db: AsyncSession,
    expense_id: UUID,
    user: Optional[User] = None
) -> Optional[Expense]:
    """
    Получает затрату по ID с проверкой прав доступа
    
    Args:
        db: Сессия БД
        expense_id: ID затраты
        user: Текущий пользователь
        
    Returns:
        Expense или None: Объект затраты
    """
    query = select(Expense).options(
        joinedload(Expense.expense_type)
    ).where(Expense.id == expense_id)
    
    # Если указан пользователь и он не админ, проверяем владельца через фуру
    if user and user.role != UserRole.ADMIN:
        query = query.join(Declaration).join(Truck).where(Truck.owner_id == user.id)
    
    result = await db.execute(query)
    return result.scalar_one_or_none()


# ====== Список затрат ======

async def get_expenses(
    db: AsyncSession,
    user: User,
    skip: int = 0,
    limit: int = 20,
    declaration_id: Optional[UUID] = None,
    expense_type_id: Optional[UUID] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None
) -> tuple[List[Expense], int]:
    """
    Получает список затрат с фильтрами и пагинацией
    
    Args:
        db: Сессия БД
        user: Текущий пользователь
        skip: Сколько записей пропустить
        limit: Максимальное количество записей
        declaration_id: Фильтр по декларации
        expense_type_id: Фильтр по типу затрат
        from_date: Фильтр по дате (от)
        to_date: Фильтр по дате (до)
        
    Returns:
        tuple: (список затрат, общее количество)
    """
    # Базовый запрос с join через Declaration и Truck для проверки прав
    query = (
        select(Expense)
        .options(joinedload(Expense.expense_type))
        .join(Declaration)
        .join(Truck)
    )
    count_query = (
        select(func.count())
        .select_from(Expense)
        .join(Declaration)
        .join(Truck)
    )
    
    # Фильтры
    filters = []
    
    # Если пользователь не админ, показываем только затраты его фур
    if user.role != UserRole.ADMIN:
        filters.append(Truck.owner_id == user.id)
    
    # Фильтр по декларации
    if declaration_id:
        filters.append(Expense.declaration_id == declaration_id)
    
    # Фильтр по типу затрат
    if expense_type_id:
        filters.append(Expense.expense_type_id == expense_type_id)
    
    # Фильтр по дате возникновения
    if from_date:
        filters.append(Expense.incurred_at >= from_date)
    if to_date:
        filters.append(Expense.incurred_at <= to_date)
    
    # Применяем фильтры
    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))
    
    # Сортировка по дате (новые сначала)
    query = query.order_by(
        Expense.incurred_at.desc().nullslast(),
        Expense.created_at.desc()
    )
    
    # Пагинация
    query = query.offset(skip).limit(limit)
    
    # Выполняем запросы
    result = await db.execute(query)
    expenses = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    return list(expenses), total


# ====== Обновление затраты ======

async def update_expense(
    db: AsyncSession,
    expense_id: UUID,
    expense_data: ExpenseUpdate,
    user: User
) -> Optional[Expense]:
    """
    Обновляет данные затраты
    
    Args:
        db: Сессия БД
        expense_id: ID затраты
        expense_data: Данные для обновления
        user: Текущий пользователь
        
    Returns:
        Expense или None: Обновлённая затрата
    """
    # Получаем затрату с проверкой прав
    expense = await get_expense_by_id(db, expense_id, user)
    if not expense:
        return None
    
    # Обновляем только переданные поля
    update_data = expense_data.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(expense, field, value)
    
    await db.commit()
    await db.refresh(expense)
    await db.refresh(expense, ['expense_type'])
    
    return expense


# ====== Удаление затраты ======

async def delete_expense(
    db: AsyncSession,
    expense_id: UUID,
    user: User
) -> bool:
    """
    Удаляет затрату
    
    Args:
        db: Сессия БД
        expense_id: ID затраты
        user: Текущий пользователь
        
    Returns:
        bool: True если удаление успешно
    """
    # Получаем затрату с проверкой прав
    expense = await get_expense_by_id(db, expense_id, user)
    if not expense:
        return False
    
    await db.delete(expense)
    await db.commit()
    
    return True


# ====== Получение затрат по декларации ======

async def get_expenses_by_declaration(
    db: AsyncSession,
    declaration_id: UUID,
    user: User
) -> List[Expense]:
    """
    Получает все затраты для конкретной декларации
    
    Args:
        db: Сессия БД
        declaration_id: ID декларации
        user: Текущий пользователь
        
    Returns:
        List[Expense]: Список затрат
    """
    query = (
        select(Expense)
        .options(joinedload(Expense.expense_type))
        .join(Declaration)
        .join(Truck)
        .where(Expense.declaration_id == declaration_id)
    )
    
    # Проверка прав доступа
    if user.role != UserRole.ADMIN:
        query = query.where(Truck.owner_id == user.id)
    
    query = query.order_by(Expense.incurred_at.desc())
    
    result = await db.execute(query)
    return list(result.scalars().all())


# ====== Суммарные затраты ======

async def get_expenses_total(
    db: AsyncSession,
    user: User,
    declaration_id: Optional[UUID] = None,
    expense_type_id: Optional[UUID] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None
) -> dict:
    """
    Получает суммарные затраты с фильтрами
    
    Args:
        db: Сессия БД
        user: Текущий пользователь
        declaration_id: Фильтр по декларации
        expense_type_id: Фильтр по типу затрат
        from_date: Фильтр по дате (от)
        to_date: Фильтр по дате (до)
        
    Returns:
        dict: Суммы затрат
    """
    query = (
        select(
            func.sum(Expense.amount).label('total_amount'),
            func.sum(Expense.vat_amount).label('total_vat'),
            func.count(Expense.id).label('count')
        )
        .select_from(Expense)
        .join(Declaration)
        .join(Truck)
    )
    
    # Фильтры
    filters = []
    
    if user.role != UserRole.ADMIN:
        filters.append(Truck.owner_id == user.id)
    
    if declaration_id:
        filters.append(Expense.declaration_id == declaration_id)
    
    if expense_type_id:
        filters.append(Expense.expense_type_id == expense_type_id)
    
    if from_date:
        filters.append(Expense.incurred_at >= from_date)
    
    if to_date:
        filters.append(Expense.incurred_at <= to_date)
    
    if filters:
        query = query.where(and_(*filters))
    
    result = await db.execute(query)
    row = result.first()
    
    return {
        "total_amount": row.total_amount or Decimal(0),
        "total_vat": row.total_vat or Decimal(0),
        "count": row.count or 0
    }