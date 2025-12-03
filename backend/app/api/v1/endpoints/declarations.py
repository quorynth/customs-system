"""
API endpoints для работы с таможенными декларациями
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import date
from uuid import UUID
import math

from app.core.database import get_db
from app.core.security import get_current_user
from app.schemas.schemas import (
    DeclarationCreate,
    DeclarationUpdate,
    DeclarationResponse,
    DeclarationDetailResponse,
    DeclarationListResponse
)
from app.crud import declarations as crud_declarations
from app.models.models import User


# Создаём роутер для declarations endpoints
router = APIRouter(prefix="/declarations", tags=["Declarations"])


# ====== Создание декларации ======

@router.post(
    "",
    response_model=DeclarationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать декларацию",
    description="Создаёт новую таможенную декларацию"
)
async def create_declaration(
    declaration_data: DeclarationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Создание новой декларации
    
    - **truck_id**: ID фуры (обязательно)
    - **declaration_number**: Номер декларации (обязательно)
    - **customs_office**: Таможенный офис
    - **declaration_date**: Дата оформления
    - **currency**: Валюта (по умолчанию EUR)
    - **exchange_rate**: Обменный курс
    - **notes**: Дополнительные заметки
    """
    # Создаём декларацию
    declaration = await crud_declarations.create_declaration(
        db, declaration_data, current_user
    )
    
    if not declaration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фура не найдена или у вас нет доступа"
        )
    
    return declaration


# ====== Получение списка деклараций ======

@router.get(
    "",
    response_model=DeclarationListResponse,
    summary="Список деклараций",
    description="Получить список деклараций с фильтрами и пагинацией"
)
async def get_declarations(
    page: int = Query(1, ge=1, description="Номер страницы"),
    page_size: int = Query(20, ge=1, le=100, description="Размер страницы"),
    truck_id: Optional[UUID] = Query(None, description="Фильтр по фуре"),
    search: Optional[str] = Query(None, description="Поиск по номеру декларации"),
    from_date: Optional[date] = Query(None, description="Фильтр по дате (от)"),
    to_date: Optional[date] = Query(None, description="Фильтр по дате (до)"),
    customs_office: Optional[str] = Query(None, description="Фильтр по таможне"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение списка деклараций
    
    Обычный пользователь видит только декларации своих фур.
    Администратор видит все декларации.
    
    Поддерживает:
    - Пагинацию
    - Поиск по номеру
    - Фильтрацию по фуре
    - Фильтрацию по датам
    - Фильтрацию по таможне
    """
    # Вычисляем offset
    skip = (page - 1) * page_size
    
    # Получаем декларации
    declarations, total = await crud_declarations.get_declarations(
        db=db,
        user=current_user,
        skip=skip,
        limit=page_size,
        truck_id=truck_id,
        search=search,
        from_date=from_date,
        to_date=to_date,
        customs_office=customs_office
    )
    
    # Вычисляем количество страниц
    pages = math.ceil(total / page_size) if total > 0 else 0
    
    return {
        "items": declarations,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages
    }


# ====== Получение декларации по ID ======

@router.get(
    "/{declaration_id}",
    response_model=DeclarationDetailResponse,
    summary="Получить декларацию",
    description="Получить детальную информацию о декларации по ID"
)
async def get_declaration(
    declaration_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение декларации по ID
    
    Возвращает декларацию вместе со списком затрат
    """
    # Получаем декларацию с затратами
    declaration = await crud_declarations.get_declaration_with_expenses(
        db, declaration_id, current_user
    )
    
    if not declaration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Декларация не найдена или у вас нет доступа"
        )
    
    return declaration


# ====== Обновление декларации ======

@router.patch(
    "/{declaration_id}",
    response_model=DeclarationResponse,
    summary="Обновить декларацию",
    description="Обновить данные декларации"
)
async def update_declaration(
    declaration_id: UUID,
    declaration_data: DeclarationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Обновление декларации
    
    Можно обновить только декларации своих фур (или любую для админа)
    """
    # Обновляем декларацию
    declaration = await crud_declarations.update_declaration(
        db, declaration_id, declaration_data, current_user
    )
    
    if not declaration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Декларация не найдена или у вас нет доступа"
        )
    
    return declaration


# ====== Удаление декларации ======

@router.delete(
    "/{declaration_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить декларацию",
    description="Удалить декларацию и все связанные данные"
)
async def delete_declaration(
    declaration_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Удаление декларации
    
    ВНИМАНИЕ: Удаляет декларацию вместе со всеми затратами!
    """
    # Удаляем декларацию
    success = await crud_declarations.delete_declaration(
        db, declaration_id, current_user
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Декларация не найдена или у вас нет доступа"
        )
    
    return None


# ====== Получение деклараций по фуре ======

@router.get(
    "/by-truck/{truck_id}",
    response_model=list[DeclarationResponse],
    summary="Декларации по фуре",
    description="Получить все декларации для конкретной фуры"
)
async def get_declarations_by_truck(
    truck_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение всех деклараций для фуры
    
    Возвращает список всех деклараций указанной фуры
    """
    declarations = await crud_declarations.get_declarations_by_truck(
        db, truck_id, current_user
    )
    
    return declarations