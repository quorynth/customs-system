"""
Инициальная миграция - создание всех таблиц

Revision ID: 001_initial
Revises: 
Create Date: 2025-09-29
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# Revision identifiers
revision = '001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Применение миграции (создание таблиц)
    """
    
    # ====== Создание ENUM типов ======
    
    # UserRole enum
    user_role_enum = postgresql.ENUM(
        'admin', 'user', 'viewer',
        name='user_role',
        create_type=True
    )
    user_role_enum.create(op.get_bind(), checkfirst=True)
    
    # EntityType enum
    entity_type_enum = postgresql.ENUM(
        'truck', 'declaration', 'expense',
        name='entity_type',
        create_type=True
    )
    entity_type_enum.create(op.get_bind(), checkfirst=True)
    
    
    # ====== Таблица users ======
    
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()'),
                  comment='Уникальный идентификатор пользователя'),
        sa.Column('email', sa.String(255), nullable=False, unique=True,
                  comment='Email пользователя (уникальный)'),
        sa.Column('password_hash', sa.String(255), nullable=False,
                  comment='Хеш пароля (bcrypt/argon2)'),
        sa.Column('full_name', sa.String(255),
                  comment='Полное имя пользователя'),
        sa.Column('role', user_role_enum, nullable=False,
                  server_default='user',
                  comment='Роль пользователя в системе'),
        sa.Column('is_active', sa.Boolean, nullable=False,
                  server_default='true',
                  comment='Активен ли аккаунт'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now(),
                  comment='Дата и время создания'),
        sa.Column('updated_at', sa.DateTime(timezone=True),
                  onupdate=sa.func.now(),
                  comment='Дата и время последнего обновления')
    )
    
    # Индексы для users
    op.create_index('ix_users_email', 'users', ['email'])
    
    
    # ====== Таблица trucks ======
    
    op.create_table(
        'trucks',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()'),
                  comment='Уникальный ID фуры'),
        sa.Column('owner_id', postgresql.UUID(as_uuid=True), nullable=False,
                  comment='ID владельца (пользователя)'),
        sa.Column('truck_number', sa.String(32), nullable=False,
                  comment='Номер фуры/ТС'),
        sa.Column('carrier_name', sa.String(255),
                  comment='Название компании-перевозчика'),
        sa.Column('departure_date', sa.Date,
                  comment='Дата отправления'),
        sa.Column('arrival_date', sa.Date,
                  comment='Дата прибытия'),
        sa.Column('notes', sa.Text,
                  comment='Дополнительные заметки'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True),
                  onupdate=sa.func.now()),
        
        # Foreign key
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'],
                                ondelete='CASCADE')
    )
    
    # Индексы для trucks
    op.create_index('idx_trucks_owner', 'trucks', ['owner_id'])
    op.create_index('idx_trucks_number', 'trucks', ['truck_number'])
    op.create_index('idx_trucks_arrival', 'trucks', ['arrival_date'])
    
    
    # ====== Таблица expense_types ======
    
    op.create_table(
        'expense_types',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()'),
                  comment='Уникальный ID типа затрат'),
        sa.Column('code', sa.String(50), nullable=False, unique=True,
                  comment='Уникальный код типа затрат'),
        sa.Column('name', sa.String(255), nullable=False,
                  comment='Название типа затрат'),
        sa.Column('is_active', sa.Boolean, nullable=False,
                  server_default='true',
                  comment='Активен ли тип затрат'),
        sa.Column('sort_order', sa.Integer,
                  server_default='0',
                  comment='Порядок отображения в списках'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now())
    )
    
    # Индексы для expense_types
    op.create_index('idx_expense_types_code', 'expense_types', ['code'])
    op.create_index('idx_expense_types_active', 'expense_types',
                    ['is_active', 'sort_order'])
    
    
    # ====== Таблица declarations ======
    
    op.create_table(
        'declarations',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()'),
                  comment='Уникальный ID декларации'),
        sa.Column('truck_id', postgresql.UUID(as_uuid=True), nullable=False,
                  comment='ID фуры'),
        sa.Column('declaration_number', sa.String(64), nullable=False,
                  comment='Номер таможенной декларации'),
        sa.Column('customs_office', sa.String(255),
                  comment='Название таможенного офиса'),
        sa.Column('declaration_date', sa.Date,
                  comment='Дата оформления декларации'),
        sa.Column('currency', sa.String(3),
                  server_default='EUR',
                  comment='Код валюты ISO 4217 (EUR, USD, UAH)'),
        sa.Column('exchange_rate', sa.Numeric(12, 6),
                  comment='Обменный курс (если нужен пересчёт)'),
        sa.Column('notes', sa.Text,
                  comment='Дополнительные заметки'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True),
                  onupdate=sa.func.now()),
        
        # Foreign key
        sa.ForeignKeyConstraint(['truck_id'], ['trucks.id'],
                                ondelete='CASCADE')
    )
    
    # Индексы для declarations
    op.create_index('idx_declarations_truck', 'declarations', ['truck_id'])
    op.create_index('idx_declarations_number', 'declarations',
                    ['declaration_number'])
    op.create_index('idx_declarations_date', 'declarations',
                    ['declaration_date'])
    
    
    # ====== Таблица expenses ======
    
    op.create_table(
        'expenses',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()'),
                  comment='Уникальный ID затраты'),
        sa.Column('declaration_id', postgresql.UUID(as_uuid=True),
                  nullable=False,
                  comment='ID декларации'),
        sa.Column('expense_type_id', postgresql.UUID(as_uuid=True),
                  nullable=False,
                  comment='ID типа затраты'),
        sa.Column('amount', sa.Numeric(14, 2), nullable=False,
                  comment='Сумма затраты'),
        sa.Column('currency', sa.String(3),
                  server_default='EUR',
                  comment='Код валюты ISO 4217'),
        sa.Column('vat_amount', sa.Numeric(14, 2),
                  comment='Сумма НДС'),
        sa.Column('description', sa.Text,
                  comment='Описание затраты'),
        sa.Column('incurred_at', sa.Date,
                  comment='Дата возникновения затраты'),
        sa.Column('created_by', postgresql.UUID(as_uuid=True),
                  comment='ID пользователя, создавшего запись'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True),
                  onupdate=sa.func.now()),
        
        # Foreign keys
        sa.ForeignKeyConstraint(['declaration_id'], ['declarations.id'],
                                ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['expense_type_id'], ['expense_types.id']),
        sa.ForeignKeyConstraint(['created_by'], ['users.id']),
        
        # Constraints
        sa.CheckConstraint('amount >= 0', name='check_amount_positive'),
        sa.CheckConstraint('vat_amount IS NULL OR vat_amount >= 0',
                          name='check_vat_positive')
    )
    
    # Индексы для expenses
    op.create_index('idx_expenses_decl', 'expenses', ['declaration_id'])
    op.create_index('idx_expenses_type', 'expenses', ['expense_type_id'])
    op.create_index('idx_expenses_incurred', 'expenses', ['incurred_at'])
    op.create_index('idx_expenses_date_range', 'expenses',
                    ['incurred_at', 'declaration_id'])
    
    
    # ====== Таблица attachments ======
    
    op.create_table(
        'attachments',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()'),
                  comment='Уникальный ID файла'),
        sa.Column('entity_type', entity_type_enum, nullable=False,
                  comment='Тип сущности (truck/declaration/expense)'),
        sa.Column('entity_id', postgresql.UUID(as_uuid=True), nullable=False,
                  comment='ID связанной сущности'),
        sa.Column('file_name', sa.String(255), nullable=False,
                  comment='Оригинальное имя файла'),
        sa.Column('file_path', sa.String(512), nullable=False,
                  comment='Путь/ключ файла в S3/MinIO'),
        sa.Column('file_size', sa.Integer,
                  comment='Размер файла в байтах'),
        sa.Column('mime_type', sa.String(100),
                  comment='MIME тип файла'),
        sa.Column('uploaded_by', postgresql.UUID(as_uuid=True),
                  nullable=False,
                  comment='ID пользователя, загрузившего файл'),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now(),
                  comment='Дата и время загрузки'),
        
        # Foreign key
        sa.ForeignKeyConstraint(['uploaded_by'], ['users.id'])
    )
    
    # Индексы для attachments
    op.create_index('idx_attachments_entity', 'attachments',
                    ['entity_type', 'entity_id'])
    
    
    # ====== Таблица audit_logs ======
    
    op.create_table(
        'audit_logs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()'),
                  comment='Уникальный ID записи аудита'),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False,
                  comment='ID пользователя'),
        sa.Column('action', sa.String(50), nullable=False,
                  comment='Тип действия (CREATE, UPDATE, DELETE)'),
        sa.Column('entity_type', sa.String(50), nullable=False,
                  comment='Тип сущности (User, Truck, Declaration, etc.)'),
        sa.Column('entity_id', postgresql.UUID(as_uuid=True),
                  comment='ID изменённой сущности'),
        sa.Column('old_values', sa.Text,
                  comment='Старые значения (JSON)'),
        sa.Column('new_values', sa.Text,
                  comment='Новые значения (JSON)'),
        sa.Column('ip_address', sa.String(45),
                  comment='IP адрес пользователя'),
        sa.Column('user_agent', sa.String(512),
                  comment='User Agent браузера'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.func.now(),
                  comment='Дата и время действия'),
        
        # Foreign key
        sa.ForeignKeyConstraint(['user_id'], ['users.id'])
    )
    
    # Индексы для audit_logs
    op.create_index('idx_audit_user', 'audit_logs', ['user_id'])
    op.create_index('idx_audit_action', 'audit_logs', ['action'])
    op.create_index('idx_audit_created', 'audit_logs', ['created_at'])
    
    
    # ====== Предзаполнение справочника типов затрат ======
    
    # Вставляем базовые типы затрат
    op.execute("""
        INSERT INTO expense_types (code, name, sort_order) VALUES
        ('transport', 'Перевозка', 1),
        ('customs_duty', 'Таможенные платежи', 2),
        ('brokerage', 'Брокерские услуги', 3),
        ('terminal_entry', 'Заезд на терминал', 4),
        ('storage', 'Хранение', 5),
        ('other', 'Прочие', 99);
    """)


def downgrade() -> None:
    """
    Откат миграции (удаление таблиц)
    """
    # Удаляем таблицы в обратном порядке (из-за foreign keys)
    op.drop_table('audit_logs')
    op.drop_table('attachments')
    op.drop_table('expenses')
    op.drop_table('declarations')
    op.drop_table('expense_types')
    op.drop_table('trucks')
    op.drop_table('users')
    
    # Удаляем ENUM типы
    op.execute('DROP TYPE IF EXISTS entity_type')
    op.execute('DROP TYPE IF EXISTS user_role')