"""
API endpoints для работы со справочником типов затрат
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from uuid import UUID

from app.core.database import get_db
from app.core.security import get_current_user, get_admin_user
from app.schemas.schemas import (
    ExpenseTypeCreate,
    ExpenseTypeUpdate,
    ExpenseTypeResponse
)
from app.crud import expense_types as crud_expense_types
from app.models.models import User


# Создаём роутер для expense_types endpoints
router = APIRouter(prefix="/expense-types", tags=["Expense Types"])


# ====== Получение списка типов затрат ======

@router.get(
    "",
    response_model=List[ExpenseTypeResponse],
    summary="Список типов затрат",
    description="Получить список всех типов затрат"
)
async def get_expense_types(
    is_active: Optional[bool] = Query(None, description="Фильтр по активности"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение списка типов затрат
    
    Доступно всем авторизованным пользователям.
    По умолчанию возвращает все типы (активные и неактивные).
    """
    # Получаем типы затрат (без пагинации, т.к. справочник небольшой)
    expense_types, _ = await crud_expense_types.get_expense_types(
        db=db,
        skip=0,
        limit=1000,
        is_active=is_active
    )
    
    return expense_types


# ====== Получение только активных типов ======

@router.get(
    "/active",
    response_model=List[ExpenseTypeResponse],
    summary="Активные типы затрат",
    description="Получить только активные типы затрат (для выпадающих списков)"
)
async def get_active_expense_types(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение активных типов затрат
    
    Используется для выпадающих списков при создании затрат.
    """
    expense_types = await crud_expense_types.get_active_expense_types(db)
    
    return expense_types


# ====== Получение типа затрат по ID ======

@router.get(
    "/{expense_type_id}",
    response_model=ExpenseTypeResponse,
    summary="Получить тип затрат",
    description="Получить информацию о типе затрат по ID"
)
async def get_expense_type(
    expense_type_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Получение типа затрат по ID
    """
    expense_type = await crud_expense_types.get_expense_type_by_id(
        db, expense_type_id
    )
    
    if not expense_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Тип затрат не найден"
        )
    
    return expense_type


# ====== Создание типа затрат (только admin) ======

@router.post(
    "",
    response_model=ExpenseTypeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать тип затрат",
    description="Создать новый тип затрат (только для администратора)"
)
async def create_expense_type(
    expense_type_data: ExpenseTypeCreate,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Создание нового типа затрат
    
    Доступно только администраторам.
    
    - **code**: Уникальный код (строчные латинские буквы, цифры и _)
    - **name**: Название типа
    - **is_active**: Активен ли (по умолчанию true)
    - **sort_order**: Порядок сортировки (по умолчанию 0)
    """
    # Создаём тип затрат
    expense_type = await crud_expense_types.create_expense_type(
        db, expense_type_data
    )
    
    return expense_type


# ====== Обновление типа затрат (только admin) ======

@router.patch(
    "/{expense_type_id}",
    response_model=ExpenseTypeResponse,
    summary="Обновить тип затрат",
    description="Обновить данные типа затрат (только для администратора)"
)
async def update_expense_type(
    expense_type_id: UUID,
    expense_type_data: ExpenseTypeUpdate,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Обновление типа затрат
    
    Доступно только администраторам.
    """
    # Обновляем тип затрат
    expense_type = await crud_expense_types.update_expense_type(
        db, expense_type_id, expense_type_data
    )
    
    if not expense_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Тип затрат не найден"
        )
    
    return expense_type


# ====== Удаление типа затрат (только admin) ======

@router.delete(
    "/{expense_type_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Удалить тип затрат",
    description="Удалить тип затрат (только для администратора)"
)
async def delete_expense_type(
    expense_type_id: UUID,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Удаление типа затрат
    
    ВНИМАНИЕ: Рекомендуется деактивировать тип вместо удаления!
    Доступно только администраторам.
    """
    # Удаляем тип затрат
    success = await crud_expense_types.delete_expense_type(db, expense_type_id)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Тип затрат не найден"
        )
    
    return None


# ====== Деактивация типа затрат (только admin) ======

@router.post(
    "/{expense_type_id}/deactivate",
    response_model=ExpenseTypeResponse,
    summary="Деактивировать тип затрат",
    description="Деактивировать тип затрат (только для администратора)"
)
async def deactivate_expense_type(
    expense_type_id: UUID,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Деактивация типа затрат
    
    Рекомендуется вместо удаления для сохранения истории.
    Доступно только администраторам.
    """
    expense_type = await crud_expense_types.deactivate_expense_type(
        db, expense_type_id
    )
    
    if not expense_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Тип затрат не найден"
        )
    
    return expense_type


# ====== Активация типа затрат (только admin) ======

@router.post(
    "/{expense_type_id}/activate",
    response_model=ExpenseTypeResponse,
    summary="Активировать тип затрат",
    description="Активировать тип затрат (только для администратора)"
)
async def activate_expense_type(
    expense_type_id: UUID,
    current_user: User = Depends(get_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Активация типа затрат
    
    Доступно только администраторам.
    """
    expense_type = await crud_expense_types.activate_expense_type(
        db, expense_type_id
    )
    
    if not expense_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Тип затрат не найден"
        )
    
    return expense_type