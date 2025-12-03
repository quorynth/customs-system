"""
Pydantic схемы для валидации входных/выходных данных API
Схемы определяют структуру данных для запросов и ответов
"""
from pydantic import BaseModel, EmailStr, Field, validator, ConfigDict
from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID
import re

from app.models.models import UserRole, EntityType


# ====== Базовые миксины ======

class TimestampMixin(BaseModel):
    """Миксин для временных меток"""
    created_at: datetime
    updated_at: Optional[datetime] = None


# ====== Схемы для пользователей ======

class UserBase(BaseModel):
    """Базовая схема пользователя"""
    email: EmailStr = Field(..., description="Email пользователя")
    full_name: Optional[str] = Field(None, max_length=255, description="ФИО пользователя")
    role: UserRole = Field(default=UserRole.USER, description="Роль в системе")


class UserCreate(UserBase):
    """Схема для создания пользователя"""
    password: str = Field(
        ..., 
        min_length=8, 
        max_length=100,
        description="Пароль (минимум 8 символов)"
    )
    
    @validator('password')
    def validate_password(cls, v):
        """
        Валидация пароля:
        - Минимум 8 символов
        - Хотя бы одна цифра
        - Хотя бы одна буква
        """
        if len(v) < 8:
            raise ValueError('Пароль должен содержать минимум 8 символов')
        if not re.search(r'\d', v):
            raise ValueError('Пароль должен содержать хотя бы одну цифру')
        if not re.search(r'[a-zA-Z]', v):
            raise ValueError('Пароль должен содержать хотя бы одну букву')
        return v


class UserUpdate(BaseModel):
    """Схема для обновления пользователя"""
    email: Optional[EmailStr] = None
    full_name: Optional[str] = Field(None, max_length=255)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


class UserChangePassword(BaseModel):
    """Схема для смены пароля"""
    old_password: str = Field(..., description="Текущий пароль")
    new_password: str = Field(..., min_length=8, description="Новый пароль")


class UserResponse(UserBase, TimestampMixin):
    """Схема ответа с данными пользователя"""
    id: UUID
    is_active: bool
    
    model_config = ConfigDict(from_attributes=True)


class UserListResponse(BaseModel):
    """Схема для списка пользователей с пагинацией"""
    items: List[UserResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ====== Схемы для типов затрат ======

class ExpenseTypeBase(BaseModel):
    """Базовая схема типа затрат"""
    code: str = Field(..., min_length=1, max_length=50, description="Уникальный код")
    name: str = Field(..., min_length=1, max_length=255, description="Название типа")
    is_active: bool = Field(default=True, description="Активен ли тип")
    sort_order: int = Field(default=0, description="Порядок сортировки")
    
    @validator('code')
    def validate_code(cls, v):
        """Код должен быть в нижнем регистре, только буквы, цифры и подчёркивание"""
        if not re.match(r'^[a-z0-9_]+$', v):
            raise ValueError('Код должен содержать только строчные латинские буквы, цифры и _')
        return v


class ExpenseTypeCreate(ExpenseTypeBase):
    """Схема для создания типа затрат"""
    pass


class ExpenseTypeUpdate(BaseModel):
    """Схема для обновления типа затрат"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None


class ExpenseTypeResponse(ExpenseTypeBase, TimestampMixin):
    """Схема ответа с данными типа затрат"""
    id: UUID
    
    model_config = ConfigDict(from_attributes=True)


# ====== Схемы для фур ======

class TruckBase(BaseModel):
    """Базовая схема фуры"""
    truck_number: str = Field(
        ..., 
        min_length=3, 
        max_length=32,
        description="Номер фуры/ТС"
    )
    carrier_name: Optional[str] = Field(None, max_length=255, description="Название перевозчика")
    departure_date: Optional[date] = Field(None, description="Дата отправления")
    arrival_date: Optional[date] = Field(None, description="Дата прибытия")
    notes: Optional[str] = Field(None, description="Заметки")
    
    @validator('truck_number')
    def validate_truck_number(cls, v):
        """Номер может содержать буквы, цифры и дефисы"""
        if not re.match(r'^[A-Za-z0-9\-]+$', v):
            raise ValueError('Номер фуры может содержать только буквы, цифры и дефисы')
        return v.upper()  # Приводим к верхнему регистру
    
    @validator('arrival_date')
    def validate_dates(cls, v, values):
        """Дата прибытия не может быть раньше даты отправления"""
        if v and 'departure_date' in values and values['departure_date']:
            if v < values['departure_date']:
                raise ValueError('Дата прибытия не может быть раньше даты отправления')
        return v


class TruckCreate(TruckBase):
    """Схема для создания фуры"""
    pass


class TruckUpdate(BaseModel):
    """Схема для обновления фуры"""
    truck_number: Optional[str] = Field(None, min_length=3, max_length=32)
    carrier_name: Optional[str] = Field(None, max_length=255)
    departure_date: Optional[date] = None
    arrival_date: Optional[date] = None
    notes: Optional[str] = None


class TruckResponse(TruckBase, TimestampMixin):
    """Схема ответа с данными фуры"""
    id: UUID
    owner_id: UUID
    declarations_count: Optional[int] = Field(0, description="Количество деклараций")
    
    model_config = ConfigDict(from_attributes=True)


class TruckDetailResponse(TruckResponse):
    """Детальная схема фуры со списком деклараций"""
    declarations: List['DeclarationResponse'] = []


class TruckListResponse(BaseModel):
    """Схема для списка фур с пагинацией"""
    items: List[TruckResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ====== Схемы для деклараций ======

class DeclarationBase(BaseModel):
    """Базовая схема декларации"""
    truck_id: UUID = Field(..., description="ID фуры")
    declaration_number: str = Field(
        ..., 
        min_length=3, 
        max_length=64,
        description="Номер декларации"
    )
    customs_office: Optional[str] = Field(None, max_length=255, description="Таможенный офис")
    declaration_date: Optional[date] = Field(None, description="Дата декларации")
    currency: str = Field(default="EUR", min_length=3, max_length=3, description="Код валюты ISO")
    exchange_rate: Optional[Decimal] = Field(None, ge=0, description="Обменный курс")
    notes: Optional[str] = Field(None, description="Заметки")
    
    @validator('currency')
    def validate_currency(cls, v):
        """Валюта должна быть в верхнем регистре"""
        return v.upper()
    
    @validator('declaration_number')
    def validate_declaration_number(cls, v):
        """Номер декларации может содержать буквы, цифры и дефисы"""
        if not re.match(r'^[A-Za-z0-9\-]+$', v):
            raise ValueError('Номер декларации может содержать только буквы, цифры и дефисы')
        return v.upper()


class DeclarationCreate(DeclarationBase):
    """Схема для создания декларации"""
    pass


class DeclarationUpdate(BaseModel):
    """Схема для обновления декларации"""
    declaration_number: Optional[str] = Field(None, min_length=3, max_length=64)
    customs_office: Optional[str] = Field(None, max_length=255)
    declaration_date: Optional[date] = None
    currency: Optional[str] = Field(None, min_length=3, max_length=3)
    exchange_rate: Optional[Decimal] = Field(None, ge=0)
    notes: Optional[str] = None


class DeclarationResponse(DeclarationBase, TimestampMixin):
    """Схема ответа с данными декларации"""
    id: UUID
    expenses_count: Optional[int] = Field(0, description="Количество затрат")
    total_amount: Optional[Decimal] = Field(Decimal(0), description="Общая сумма затрат")
    
    model_config = ConfigDict(from_attributes=True)


class DeclarationDetailResponse(DeclarationResponse):
    """Детальная схема декларации со списком затрат"""
    expenses: List['ExpenseResponse'] = []


class DeclarationListResponse(BaseModel):
    """Схема для списка деклараций с пагинацией"""
    items: List[DeclarationResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ====== Схемы для затрат ======

class ExpenseBase(BaseModel):
    """Базовая схема затраты"""
    declaration_id: UUID = Field(..., description="ID декларации")
    expense_type_id: UUID = Field(..., description="ID типа затрат")
    amount: Decimal = Field(..., ge=0, decimal_places=2, description="Сумма затраты")
    currency: str = Field(default="EUR", min_length=3, max_length=3, description="Код валюты")
    vat_amount: Optional[Decimal] = Field(None, ge=0, decimal_places=2, description="Сумма НДС")
    description: Optional[str] = Field(None, description="Описание затраты")
    incurred_at: Optional[date] = Field(None, description="Дата возникновения")
    
    @validator('currency')
    def validate_currency(cls, v):
        """Валюта в верхнем регистре"""
        return v.upper()


class ExpenseCreate(ExpenseBase):
    """Схема для создания затраты"""
    pass


class ExpenseUpdate(BaseModel):
    """Схема для обновления затраты"""
    expense_type_id: Optional[UUID] = None
    amount: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    currency: Optional[str] = Field(None, min_length=3, max_length=3)
    vat_amount: Optional[Decimal] = Field(None, ge=0, decimal_places=2)
    description: Optional[str] = None
    incurred_at: Optional[date] = None


class ExpenseResponse(ExpenseBase, TimestampMixin):
    """Схема ответа с данными затраты"""
    id: UUID
    created_by: Optional[UUID] = None
    expense_type: Optional[ExpenseTypeResponse] = None  # Вложенный тип затраты
    
    model_config = ConfigDict(from_attributes=True)


class ExpenseListResponse(BaseModel):
    """Схема для списка затрат с пагинацией"""
    items: List[ExpenseResponse]
    total: int
    page: int
    page_size: int
    pages: int


# ====== Схемы для аутентификации ======

class TokenResponse(BaseModel):
    """Схема ответа с токенами"""
    access_token: str = Field(..., description="Access token (JWT)")
    refresh_token: str = Field(..., description="Refresh token (JWT)")
    token_type: str = Field(default="bearer", description="Тип токена")
    expires_in: int = Field(..., description="Срок действия access token в секундах")


class LoginRequest(BaseModel):
    """Схема для логина"""
    email: EmailStr = Field(..., description="Email")
    password: str = Field(..., description="Пароль")


class RefreshTokenRequest(BaseModel):
    """Схема для обновления токена"""
    refresh_token: str = Field(..., description="Refresh token")


# ====== Схемы для файлов ======

class AttachmentResponse(BaseModel):
    """Схема ответа с данными файла"""
    id: UUID
    entity_type: EntityType
    entity_id: UUID
    file_name: str
    file_size: Optional[int] = None
    mime_type: Optional[str] = None
    uploaded_by: UUID
    uploaded_at: datetime
    download_url: Optional[str] = None  # URL для скачивания
    
    model_config = ConfigDict(from_attributes=True)


# ====== Схемы для отчётов ======

class ReportPeriodRequest(BaseModel):
    """Схема запроса отчёта за период"""
    from_date: date = Field(..., description="Дата начала периода")
    to_date: date = Field(..., description="Дата окончания периода")
    group_by: str = Field(
        default="type", 
        description="Группировка (type/month/declaration/truck)"
    )
    currency: str = Field(default="EUR", description="Валюта отчёта")
    
    @validator('to_date')
    def validate_dates(cls, v, values):
        """Дата окончания не может быть раньше даты начала"""
        if 'from_date' in values and v < values['from_date']:
            raise ValueError('Дата окончания не может быть раньше даты начала')
        return v


class ReportExportRequest(BaseModel):
    """Схема запроса экспорта отчёта"""
    report_type: str = Field(..., description="Тип отчёта (truck/declaration/period)")
    filters: dict = Field(default={}, description="Фильтры отчёта")
    format: str = Field(default="xlsx", description="Формат (xlsx/pdf)")
    
    @validator('format')
    def validate_format(cls, v):
        """Формат должен быть xlsx или pdf"""
        if v.lower() not in ['xlsx', 'pdf']:
            raise ValueError('Формат должен быть xlsx или pdf')
        return v.lower()


class ReportGroupItem(BaseModel):
    """Элемент группировки в отчёте"""
    label: str = Field(..., description="Метка группы")
    total: Decimal = Field(..., description="Сумма")
    count: int = Field(default=0, description="Количество записей")


class ReportPeriodResponse(BaseModel):
    """Схема ответа отчёта за период"""
    period: dict = Field(..., description="Период отчёта")
    currency: str = Field(..., description="Валюта")
    groups: List[ReportGroupItem] = Field(..., description="Группы")
    grand_total: Decimal = Field(..., description="Общая сумма")
    records_count: int = Field(..., description="Всего записей")


# Разрешаем forward references для вложенных схем
TruckDetailResponse.model_rebuild()
DeclarationDetailResponse.model_rebuild()