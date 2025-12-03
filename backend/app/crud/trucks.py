"""
CRUD операции для работы с фурами (транспортными средствами)
"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_
from sqlalchemy.orm import selectinload
from uuid import UUID
from datetime import date

from app.models.models import Truck, User, UserRole
from app.schemas.schemas import TruckCreate, TruckUpdate


# ====== Создание фуры ======

async def create_truck(
    db: AsyncSession,
    truck_data: TruckCreate,
    owner_id: UUID
) -> Truck:
    """
    Создаёт новую фуру
    
    Args:
        db: Сессия БД
        truck_data: Данные для создания фуры
        owner_id: ID владельца (пользователя)
        
    Returns:
        Truck: Созданная фура
    """
    # Создаём объект фуры
    db_truck = Truck(
        **truck_data.model_dump(),
        owner_id=owner_id
    )
    
    db.add(db_truck)
    await db.commit()
    await db.refresh(db_truck)
    
    return db_truck


# ====== Получение фуры ======

async def get_truck_by_id(
    db: AsyncSession,
    truck_id: UUID,
    user: Optional[User] = None
) -> Optional[Truck]:
    """
    Получает фуру по ID с проверкой прав доступа
    
    Args:
        db: Сессия БД
        truck_id: ID фуры
        user: Текущий пользователь (для проверки прав)
        
    Returns:
        Truck или None: Объект фуры
    """
    query = select(Truck).where(Truck.id == truck_id)
    
    # Если указан пользователь и он не админ, показываем только его фуры
    if user and user.role != UserRole.ADMIN:
        query = query.where(Truck.owner_id == user.id)
    
    result = await db.execute(query)
    return result.scalar_one_or_none()


async def get_truck_with_declarations(
    db: AsyncSession,
    truck_id: UUID,
    user: Optional[User] = None
) -> Optional[Truck]:
    """
    Получает фуру вместе со всеми декларациями
    
    Args:
        db: Сессия БД
        truck_id: ID фуры
        user: Текущий пользователь
        
    Returns:
        Truck или None: Фура с декларациями
    """
    query = select(Truck).options(
        selectinload(Truck.declarations)
    ).where(Truck.id == truck_id)
    
    # Проверка прав доступа
    if user and user.role != UserRole.ADMIN:
        query = query.where(Truck.owner_id == user.id)
    
    result = await db.execute(query)
    return result.scalar_one_or_none()


# ====== Список фур ======

async def get_trucks(
    db: AsyncSession,
    user: User,
    skip: int = 0,
    limit: int = 20,
    search: Optional[str] = None,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None,
    carrier_name: Optional[str] = None
) -> tuple[List[Truck], int]:
    """
    Получает список фур с фильтрами и пагинацией
    
    Args:
        db: Сессия БД
        user: Текущий пользователь
        skip: Сколько записей пропустить (offset)
        limit: Максимальное количество записей
        search: Поисковый запрос (по номеру фуры)
        from_date: Фильтр по дате прибытия (от)
        to_date: Фильтр по дате прибытия (до)
        carrier_name: Фильтр по названию перевозчика
        
    Returns:
        tuple: (список фур, общее количество)
    """
    # Базовый запрос
    query = select(Truck)
    count_query = select(func.count()).select_from(Truck)
    
    # Фильтры
    filters = []
    
    # Если пользователь не админ, показываем только его фуры
    if user.role != UserRole.ADMIN:
        filters.append(Truck.owner_id == user.id)
    
    # Поиск по номеру фуры
    if search:
        filters.append(Truck.truck_number.ilike(f"%{search}%"))
    
    # Фильтр по дате прибытия
    if from_date:
        filters.append(Truck.arrival_date >= from_date)
    if to_date:
        filters.append(Truck.arrival_date <= to_date)
    
    # Фильтр по перевозчику
    if carrier_name:
        filters.append(Truck.carrier_name.ilike(f"%{carrier_name}%"))
    
    # Применяем фильтры
    if filters:
        query = query.where(and_(*filters))
        count_query = count_query.where(and_(*filters))
    
    # Сортировка по дате прибытия (новые сначала)
    query = query.order_by(Truck.arrival_date.desc().nullslast(), Truck.created_at.desc())
    
    # Пагинация
    query = query.offset(skip).limit(limit)
    
    # Выполняем запросы
    result = await db.execute(query)
    trucks = result.scalars().all()
    
    count_result = await db.execute(count_query)
    total = count_result.scalar()
    
    return list(trucks), total


# ====== Обновление фуры ======

async def update_truck(
    db: AsyncSession,
    truck_id: UUID,
    truck_data: TruckUpdate,
    user: User
) -> Optional[Truck]:
    """
    Обновляет данные фуры
    
    Args:
        db: Сессия БД
        truck_id: ID фуры
        truck_data: Данные для обновления
        user: Текущий пользователь
        
    Returns:
        Truck или None: Обновлённая фура
    """
    # Получаем фуру с проверкой прав
    truck = await get_truck_by_id(db, truck_id, user)
    if not truck:
        return None
    
    # Проверяем права на редактирование
    if user.role != UserRole.ADMIN and truck.owner_id != user.id:
        return None
    
    # Обновляем только переданные поля
    update_data = truck_data.model_dump(exclude_unset=True)
    
    for field, value in update_data.items():
        setattr(truck, field, value)
    
    await db.commit()
    await db.refresh(truck)
    
    return truck


# ====== Удаление фуры ======

async def delete_truck(
    db: AsyncSession,
    truck_id: UUID,
    user: User
) -> bool:
    """
    Удаляет фуру
    
    Args:
        db: Сессия БД
        truck_id: ID фуры
        user: Текущий пользователь
        
    Returns:
        bool: True если удаление успешно
    """
    # Получаем фуру с проверкой прав
    truck = await get_truck_by_id(db, truck_id, user)
    if not truck:
        return False
    
    # Проверяем права на удаление
    if user.role != UserRole.ADMIN and truck.owner_id != user.id:
        return False
    
    await db.delete(truck)
    await db.commit()
    
    return True


# ====== Статистика ======

async def get_trucks_statistics(
    db: AsyncSession,
    user: User,
    from_date: Optional[date] = None,
    to_date: Optional[date] = None
) -> dict:
    """
    Получает статистику по фурам
    
    Args:
        db: Сессия БД
        user: Текущий пользователь
        from_date: Дата начала периода
        to_date: Дата окончания периода
        
    Returns:
        dict: Статистика
    """
    # Базовый запрос
    query = select(func.count(Truck.id)).select_from(Truck)
    
    # Фильтр по пользователю
    if user.role != UserRole.ADMIN:
        query = query.where(Truck.owner_id == user.id)
    
    # Фильтр по датам
    if from_date:
        query = query.where(Truck.arrival_date >= from_date)
    if to_date:
        query = query.where(Truck.arrival_date <= to_date)
    
    # Подсчёт общего количества
    result = await db.execute(query)
    total_trucks = result.scalar()
    
    # Можно добавить другие метрики
    # Например, количество фур по перевозчикам, средний срок доставки и т.д.
    
    return {
        "total_trucks": total_trucks,
        "period": {
            "from": from_date.isoformat() if from_date else None,
            "to": to_date.isoformat() if to_date else None
        }
    }