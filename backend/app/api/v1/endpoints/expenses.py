"""
API endpoints для работы с затратами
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
    ExpenseCreate,
    ExpenseUpdate,
    ExpenseResponse,
    ExpenseListResponse
)
from app.crud import expenses as crud_expenses
from app.models.models import User


# Создаём роутер для expenses endpoints
router = APIRouter(prefix="/expenses", tags=["Expenses"])


# ====== Создание затраты ======

@router.post(
    "",
    response_model=ExpenseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать затрату",
    description="Создаёт новую затрату для декларации"
)
async def create_expense(
    expense_data: ExpenseCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Создание новой затраты
    
    - **declaration_id**: ID декларации (обязательно)
    - **expense_type_id**: ID типа затрат (обязательно)
    - **amount**: Сумма (обязательно)
    - **currency**: Валюта (по умолчанию EUR)
    - **vat_amount**: Сумма НДС
    - **description**: Описание
    - **incurred_at**: Дата возникновения
    """
    # Создаём затрату
    expense = await crud_expenses.create_expense(db, expense_data, current_user)
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Декларация не найдена или у вас нет доступа"
        )
    
    return expense


# ====== Получение списка затрат ======

@router.get(
    "",
    response_model=ExpenseListResponse,
    summary="Список затрат",
    description="Получить список затрат с фильтрами и пагинацией"
)
async def get_expenses(
    page: int = Query(1, ge=1, description="Номер страницы"),
    page_size: int = Query(20, ge=1, le=100, description="Размер страницы"),
    declaration_id: Optional[UUID] = Query(None, description="Фильтр по декларации"),
    expense_type_id: Optional[UUID] = Query(None, description="Фильтр по типу затрат"),
    from_date: Optional[date] = Query(None, description="Фильтр по дате (от)"),
    to_date: Optional[date] = Query(None, description="Фильтр по дате (до)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение списка затрат
    
    Обычный пользователь видит только затраты своих деклараций.
    Администратор видит все затраты.
    
    Поддерживает:
    - Пагинацию
    - Фильтрацию по декларации
    - Фильтрацию по типу затрат
    - Фильтрацию по датам
    """
    # Вычисляем offset
    skip = (page - 1) * page_size
    
    # Получаем затраты
    expenses, total = await crud_expenses.get_expenses(
        db=db,
        user=current_user,
        skip=skip,
        limit=page_size,
        declaration_id=declaration_id,
        expense_type_id=expense_type_id,
        from_date=from_date,
        to_date=to_date
    )
    
    # Вычисляем количество страниц
    pages = math.ceil(total / page_size) if total > 0 else 0
    
    return {
        "items": expenses,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages
    }


# ====== Получение затраты по ID ======

@router.get(
    "/{expense_id}",
    response_model=ExpenseResponse,
    summary="Получить затрату",
    description="Получить информацию о затрате по ID"
)
async def get_expense(
    expense_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение затраты по ID
    """
    # Получаем затрату
    expense = await crud_expenses.get_expense_by_id(db, expense_id, current_user)
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Затрата не найдена или у вас нет доступа"
        )
    
    return expense


# ====== Обновление затраты ======

@router.patch(
    "/{expense_id}",
    response_model=ExpenseResponse,
    summary="Обновить затрату",
    description="Обновить данные затраты"
)
async def update_expense(
    expense_id: UUID,
    expense_data: ExpenseUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Обновление затраты
    
    Можно обновить только затраты своих деклараций (или любую для админа)
    """
    # Обновляем затрату
    expense = await crud_expenses.update_expense(
        db, expense_id, expense_data, current_user
    )
    
    if not expense:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Затрата не найдена или у вас нет доступа"
        )
    
    return expense


# ====== Удаление затраты ======

@router.delete(
    "/{expense_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить затрату",
    description="Удалить затрату"
)
async def delete_expense(
    expense_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Удаление затраты
    """
    # Удаляем затрату
    success = await crud_expenses.delete_expense(db, expense_id, current_user)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Затрата не найдена или у вас нет доступа"
        )
    
    return None


# ====== Получение затрат по декларации ======

@router.get(
    "/by-declaration/{declaration_id}",
    response_model=list[ExpenseResponse],
    summary="Затраты по декларации",
    description="Получить все затраты для конкретной декларации"
)
async def get_expenses_by_declaration(
    declaration_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение всех затрат для декларации
    """
    expenses = await crud_expenses.get_expenses_by_declaration(
        db, declaration_id, current_user
    )
    
    return expenses


# ====== Суммарные затраты ======

@router.get(
    "/stats/total",
    summary="Суммарные затраты",
    description="Получить суммарные затраты с фильтрами"
)
async def get_expenses_total(
    declaration_id: Optional[UUID] = Query(None, description="Фильтр по декларации"),
    expense_type_id: Optional[UUID] = Query(None, description="Фильтр по типу"),
    from_date: Optional[date] = Query(None, description="Фильтр по дате (от)"),
    to_date: Optional[date] = Query(None, description="Фильтр по дате (до)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Суммарные затраты с фильтрами
    
    Возвращает:
    - Общую сумму затрат
    - Общую сумму НДС
    - Количество записей
    """
    totals = await crud_expenses.get_expenses_total(
        db=db,
        user=current_user,
        declaration_id=declaration_id,
        expense_type_id=expense_type_id,
        from_date=from_date,
        to_date=to_date
    )
    
    return totals