"""
API endpoints для работы с фурами (транспортными средствами)
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import date
from uuid import UUID

from app.core.database import get_db
from app.core.security import get_current_user
from app.schemas.schemas import (
    TruckCreate,
    TruckUpdate,
    TruckResponse,
    TruckDetailResponse,
    TruckListResponse
)
from app.crud import trucks as crud_trucks
from app.models.models import User
import math


# Создаём роутер для trucks endpoints
router = APIRouter(prefix="/trucks", tags=["Trucks"])


# ====== Создание фуры ======

@router.post(
    "",
    response_model=TruckResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать фуру",
    description="Создаёт новую фуру (транспортное средство)"
)
async def create_truck(
    truck_data: TruckCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Создание новой фуры
    
    - **truck_number**: Номер фуры/ТС (обязательно)
    - **carrier_name**: Название перевозчика
    - **departure_date**: Дата отправления
    - **arrival_date**: Дата прибытия
    - **notes**: Дополнительные заметки
    """
    # Создаём фуру для текущего пользователя
    truck = await crud_trucks.create_truck(db, truck_data, current_user.id)
    
    return truck


# ====== Получение списка фур ======

@router.get(
    "",
    response_model=TruckListResponse,
    summary="Список фур",
    description="Получить список фур с фильтрами и пагинацией"
)
async def get_trucks(
    page: int = Query(1, ge=1, description="Номер страницы"),
    page_size: int = Query(20, ge=1, le=100, description="Размер страницы"),
    search: Optional[str] = Query(None, description="Поиск по номеру фуры"),
    from_date: Optional[date] = Query(None, description="Фильтр по дате прибытия (от)"),
    to_date: Optional[date] = Query(None, description="Фильтр по дате прибытия (до)"),
    carrier_name: Optional[str] = Query(None, description="Фильтр по названию перевозчика"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение списка фур
    
    Обычный пользователь видит только свои фуры.
    Администратор видит все фуры.
    
    Поддерживает:
    - Пагинацию
    - Поиск по номеру
    - Фильтрацию по датам
    - Фильтрацию по перевозчику
    """
    # Вычисляем offset
    skip = (page - 1) * page_size
    
    # Получаем фуры
    trucks, total = await crud_trucks.get_trucks(
        db=db,
        user=current_user,
        skip=skip,
        limit=page_size,
        search=search,
        from_date=from_date,
        to_date=to_date,
        carrier_name=carrier_name
    )
    
    # Вычисляем количество страниц
    pages = math.ceil(total / page_size) if total > 0 else 0
    
    return {
        "items": trucks,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages
    }


# ====== Получение фуры по ID ======

@router.get(
    "/{truck_id}",
    response_model=TruckDetailResponse,
    summary="Получить фуру",
    description="Получить детальную информацию о фуре по ID"
)
async def get_truck(
    truck_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение фуры по ID
    
    Возвращает фуру вместе со списком деклараций
    """
    # Получаем фуру с декларациями
    truck = await crud_trucks.get_truck_with_declarations(db, truck_id, current_user)
    
    if not truck:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фура не найдена или у вас нет доступа"
        )
    
    return truck


# ====== Обновление фуры ======

@router.patch(
    "/{truck_id}",
    response_model=TruckResponse,
    summary="Обновить фуру",
    description="Обновить данные фуры"
)
async def update_truck(
    truck_id: UUID,
    truck_data: TruckUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Обновление фуры
    
    Можно обновить только свою фуру (или любую для админа)
    """
    # Обновляем фуру
    truck = await crud_trucks.update_truck(db, truck_id, truck_data, current_user)
    
    if not truck:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фура не найдена или у вас нет доступа"
        )
    
    return truck


# ====== Удаление фуры ======

@router.delete(
    "/{truck_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить фуру",
    description="Удалить фуру и все связанные данные"
)
async def delete_truck(
    truck_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Удаление фуры
    
    ВНИМАНИЕ: Удаляет фуру вместе со всеми декларациями и затратами!
    """
    # Удаляем фуру
    success = await crud_trucks.delete_truck(db, truck_id, current_user)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фура не найдена или у вас нет доступа"
        )
    
    return None


# ====== Статистика по фурам ======

@router.get(
    "/stats/overview",
    summary="Статистика по фурам",
    description="Получить общую статистику по фурам"
)
async def get_trucks_stats(
    from_date: Optional[date] = Query(None, description="Начало периода"),
    to_date: Optional[date] = Query(None, description="Конец периода"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Статистика по фурам
    
    Возвращает общую статистику за указанный период
    """
    stats = await crud_trucks.get_trucks_statistics(
        db=db,
        user=current_user,
        from_date=from_date,
        to_date=to_date
    )
    
    return stats