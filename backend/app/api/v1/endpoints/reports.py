"""
API endpoints для генерации отчётов
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional
from datetime import date
from uuid import UUID
from decimal import Decimal

from app.core.database import get_db
from app.core.security import get_current_user
from app.schemas.schemas import ReportPeriodRequest, ReportPeriodResponse, ReportGroupItem
from app.crud import trucks as crud_trucks
from app.crud import declarations as crud_declarations
from app.crud import expenses as crud_expenses
from app.models.models import User, Expense, ExpenseType, Declaration, Truck
from app.services.reports import export_report


# Создаём роутер для reports endpoints
router = APIRouter(prefix="/reports", tags=["Reports"])


# ====== Отчёт по фуре ======

@router.get(
    "/truck/{truck_id}",
    summary="Отчёт по фуре",
    description="Генерирует отчёт по конкретной фуре"
)
async def get_truck_report(
    truck_id: UUID,
    format: str = Query("xlsx", description="Формат отчёта (xlsx или pdf)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Отчёт по фуре
    
    Включает:
    - Информацию о фуре
    - Список деклараций
    - Суммы затрат по декларациям
    """
    # Получаем фуру с декларациями
    truck = await crud_trucks.get_truck_with_declarations(db, truck_id, current_user)
    
    if not truck:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Фура не найдена или у вас нет доступа"
        )
    
    # Подготавливаем данные для отчёта
    truck_data = {
        "truck_number": truck.truck_number,
        "carrier_name": truck.carrier_name,
        "departure_date": truck.departure_date,
        "arrival_date": truck.arrival_date,
        "declarations": []
    }
    
    # Добавляем декларации с затратами
    for declaration in truck.declarations:
        # Получаем затраты для декларации
        expenses = await crud_expenses.get_expenses_by_declaration(
            db, declaration.id, current_user
        )
        
        decl_data = {
            "declaration_number": declaration.declaration_number,
            "customs_office": declaration.customs_office,
            "declaration_date": declaration.declaration_date,
            "currency": declaration.currency,
            "expenses": [
                {
                    "amount": exp.amount,
                    "vat_amount": exp.vat_amount,
                    "expense_type": {
                        "name": exp.expense_type.name if exp.expense_type else "-"
                    }
                }
                for exp in expenses
            ]
        }
        truck_data["declarations"].append(decl_data)
    
    # Генерируем отчёт
    report_file = await export_report("truck", truck_data, format)
    
    # Возвращаем файл
    filename = f"truck_report_{truck.truck_number}_{date.today()}.{format}"
    media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if format == "xlsx" else "application/pdf"
    
    return StreamingResponse(
        report_file,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# ====== Отчёт по декларации ======

@router.get(
    "/declaration/{declaration_id}",
    summary="Отчёт по декларации",
    description="Генерирует отчёт по конкретной декларации"
)
async def get_declaration_report(
    declaration_id: UUID,
    format: str = Query("xlsx", description="Формат отчёта (xlsx или pdf)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Отчёт по декларации
    
    Включает:
    - Информацию о декларации
    - Список затрат с детализацией
    - Суммы по типам затрат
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
    
    # Подготавливаем данные для отчёта
    declaration_data = {
        "declaration_number": declaration.declaration_number,
        "customs_office": declaration.customs_office,
        "declaration_date": declaration.declaration_date,
        "currency": declaration.currency,
        "expenses": [
            {
                "amount": exp.amount,
                "vat_amount": exp.vat_amount,
                "incurred_at": exp.incurred_at,
                "description": exp.description,
                "expense_type": {
                    "name": exp.expense_type.name if exp.expense_type else "-"
                }
            }
            for exp in declaration.expenses
        ]
    }
    
    # Генерируем отчёт
    report_file = await export_report("declaration", declaration_data, format)
    
    # Возвращаем файл
    filename = f"declaration_report_{declaration.declaration_number}_{date.today()}.{format}"
    media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if format == "xlsx" else "application/pdf"
    
    return StreamingResponse(
        report_file,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


# ====== Отчёт за период ======

@router.get(
    "/period",
    response_model=ReportPeriodResponse,
    summary="Отчёт за период",
    description="Генерирует отчёт по затратам за указанный период"
)
async def get_period_report(
    from_date: date = Query(..., description="Начало периода"),
    to_date: date = Query(..., description="Конец периода"),
    group_by: str = Query("type", description="Группировка (type, month, declaration, truck)"),
    currency: str = Query("EUR", description="Валюта отчёта"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Отчёт за период
    
    Группировка данных:
    - **type**: по типам затрат
    - **month**: по месяцам
    - **declaration**: по декларациям
    - **truck**: по фурам
    """
    # Базовый запрос с фильтрами
    query = (
        select(
            ExpenseType.name.label('label'),
            func.sum(Expense.amount).label('total'),
            func.count(Expense.id).label('count')
        )
        .select_from(Expense)
        .join(ExpenseType)
        .join(Declaration)
        .join(Truck)
        .where(Expense.incurred_at >= from_date)
        .where(Expense.incurred_at <= to_date)
    )
    
    # Фильтр по пользователю
    if current_user.role.value != "admin":
        query = query.where(Truck.owner_id == current_user.id)
    
    # Группировка
    if group_by == "type":
        query = query.group_by(ExpenseType.name)
    # TODO: Добавить другие варианты группировки
    
    query = query.order_by(func.sum(Expense.amount).desc())
    
    # Выполняем запрос
    result = await db.execute(query)
    rows = result.all()
    
    # Формируем группы
    groups = []
    grand_total = Decimal(0)
    total_count = 0
    
    for row in rows:
        groups.append({
            "label": row.label,
            "total": row.total or Decimal(0),
            "count": row.count or 0
        })
        grand_total += (row.total or Decimal(0))
        total_count += (row.count or 0)
    
    return {
        "period": {
            "from": from_date.isoformat(),
            "to": to_date.isoformat()
        },
        "currency": currency,
        "groups": groups,
        "grand_total": grand_total,
        "records_count": total_count
    }


# ====== Экспорт отчёта за период ======

@router.get(
    "/period/export",
    summary="Экспорт отчёта за период",
    description="Экспортирует отчёт за период в файл"
)
async def export_period_report(
    from_date: date = Query(..., description="Начало периода"),
    to_date: date = Query(..., description="Конец периода"),
    group_by: str = Query("type", description="Группировка"),
    format: str = Query("xlsx", description="Формат (xlsx или pdf)"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Экспорт отчёта за период в файл
    """
    # Получаем данные отчёта
    report_data = await get_period_report(
        from_date, to_date, group_by, "EUR", current_user, db
    )
    
    # Добавляем даты
    period_data = {
        **report_data,
        "from_date": from_date,
        "to_date": to_date
    }
    
    # Генерируем отчёт
    report_file = await export_report("period", period_data, format)
    
    # Возвращаем файл
    filename = f"period_report_{from_date}_{to_date}.{format}"
    media_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" if format == "xlsx" else "application/pdf"
    
    return StreamingResponse(
        report_file,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )