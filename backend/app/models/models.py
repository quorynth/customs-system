"""
SQLAlchemy модели базы данных
Описывают структуру таблиц и связи между ними
"""
from sqlalchemy import (
    Column, String, Text, Date, DateTime, Numeric, Boolean, Integer,
    ForeignKey, Enum as SQLEnum, CheckConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid
import enum

from app.core.database import Base


# ====== Enum типы ======

class UserRole(str, enum.Enum):
    """Роли пользователей в системе"""
    ADMIN = "admin"
    USER = "user"
    VIEWER = "viewer"


class EntityType(str, enum.Enum):
    """Типы сущностей для вложений"""
    TRUCK = "truck"
    DECLARATION = "declaration"
    EXPENSE = "expense"


# ====== Модель пользователя ======

class User(Base):
    """Таблица пользователей системы"""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255))
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.USER)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    trucks = relationship("Truck", back_populates="owner", cascade="all, delete-orphan")
    created_expenses = relationship("Expense", back_populates="creator")
    uploaded_files = relationship("Attachment", back_populates="uploader")
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email})>"


# ====== Модель фуры ======

class Truck(Base):
    """Таблица фур (транспортных средств)"""
    __tablename__ = "trucks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    truck_number = Column(String(32), nullable=False, index=True)
    carrier_name = Column(String(255))
    departure_date = Column(Date)
    arrival_date = Column(Date, index=True)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    owner = relationship("User", back_populates="trucks")
    declarations = relationship("Declaration", back_populates="truck", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Truck(id={self.id}, number={self.truck_number})>"


# ====== Модель декларации ======

class Declaration(Base):
    """Таблица таможенных деклараций"""
    __tablename__ = "declarations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    truck_id = Column(UUID(as_uuid=True), ForeignKey("trucks.id", ondelete="CASCADE"), nullable=False, index=True)
    declaration_number = Column(String(64), nullable=False, index=True)
    customs_office = Column(String(255))
    declaration_date = Column(Date, index=True)
    currency = Column(String(3), default="EUR")
    exchange_rate = Column(Numeric(12, 6))
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Связи
    truck = relationship("Truck", back_populates="declarations")
    expenses = relationship("Expense", back_populates="declaration", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Declaration(id={self.id}, number={self.declaration_number})>"


# ====== Модель типа затрат ======

class ExpenseType(Base):
    """Справочник типов затрат"""
    __tablename__ = "expense_types"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Связи
    expenses = relationship("Expense", back_populates="expense_type")
    
    def __repr__(self):
        return f"<ExpenseType(code={self.code}, name={self.name})>"


# ====== Модель затрат ======

class Expense(Base):
    """Таблица затрат"""
    __tablename__ = "expenses"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    declaration_id = Column(UUID(as_uuid=True), ForeignKey("declarations.id", ondelete="CASCADE"), nullable=False, index=True)
    expense_type_id = Column(UUID(as_uuid=True), ForeignKey("expense_types.id"), nullable=False, index=True)
    amount = Column(Numeric(14, 2), nullable=False)
    currency = Column(String(3), default="EUR")
    vat_amount = Column(Numeric(14, 2))
    description = Column(Text)
    incurred_at = Column(Date, index=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Ограничения
    __table_args__ = (
        CheckConstraint('amount >= 0', name='check_amount_positive'),
        CheckConstraint('vat_amount IS NULL OR vat_amount >= 0', name='check_vat_positive'),
    )
    
    # Связи
    declaration = relationship("Declaration", back_populates="expenses")
    expense_type = relationship("ExpenseType", back_populates="expenses")
    creator = relationship("User", back_populates="created_expenses")
    
    def __repr__(self):
        return f"<Expense(id={self.id}, amount={self.amount} {self.currency})>"


# ====== Модель вложений ======

class Attachment(Base):
    """Таблица вложений (файлов)"""
    __tablename__ = "attachments"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entity_type = Column(SQLEnum(EntityType), nullable=False, index=True)
    entity_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_size = Column(Integer)
    mime_type = Column(String(100))
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Связи
    uploader = relationship("User", back_populates="uploaded_files")
    
    def __repr__(self):
        return f"<Attachment(id={self.id}, file={self.file_name})>"


# ====== Модель аудита ======

class AuditLog(Base):
    """Таблица аудита действий пользователей"""
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    action = Column(String(50), nullable=False, index=True)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(UUID(as_uuid=True))
    old_values = Column(Text)
    new_values = Column(Text)
    ip_address = Column(String(45))
    user_agent = Column(String(512))
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    
    def __repr__(self):
        return f"<AuditLog(user_id={self.user_id}, action={self.action}, entity={self.entity_type})>"


# ====== Индексы ======

Index('idx_attachments_entity', Attachment.entity_type, Attachment.entity_id)
Index('idx_expense_types_active', ExpenseType.is_active, ExpenseType.sort_order)
Index('idx_expenses_date_range', Expense.incurred_at, Expense.declaration_id)