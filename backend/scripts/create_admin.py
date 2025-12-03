"""
Скрипт для создания первого администратора
Используется при первичной настройке системы
"""
import asyncio
import sys
from pathlib import Path

# Добавляем корневую директорию в путь
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.core.config import settings
from app.core.security import hash_password
from app.models.models import User, UserRole


async def create_admin_user():
    """
    Создаёт пользователя с ролью администратора
    """
    print("=" * 60)
    print("🔧 Создание администратора системы")
    print("=" * 60)
    
    # Подключаемся к БД
    ASYNC_DATABASE_URL = settings.DATABASE_URL.replace(
        "postgresql://", "postgresql+asyncpg://"
    )
    
    engine = create_async_engine(ASYNC_DATABASE_URL, echo=False)
    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    # Запрашиваем данные администратора
    print("\nВведите данные администратора:\n")
    
    email = input("Email: ").strip()
    if not email or "@" not in email:
        print("❌ Некорректный email!")
        return
    
    full_name = input("Полное имя: ").strip()
    if not full_name:
        full_name = "Администратор"
    
    password = input("Пароль (минимум 8 символов): ").strip()
    if len(password) < 8:
        print("❌ Пароль должен содержать минимум 8 символов!")
        return
    
    password_confirm = input("Подтвердите пароль: ").strip()
    if password != password_confirm:
        print("❌ Пароли не совпадают!")
        return
    
    # Создаём администратора
    async with AsyncSessionLocal() as session:
        try:
            # Проверяем, не существует ли уже пользователь с таким email
            from sqlalchemy import select
            result = await session.execute(
                select(User).where(User.email == email)
            )
            existing_user = result.scalar_one_or_none()
            
            if existing_user:
                print(f"\n❌ Пользователь с email {email} уже существует!")
                
                # Предлагаем сделать его админом
                make_admin = input("\nСделать этого пользователя администратором? (y/n): ")
                if make_admin.lower() == 'y':
                    existing_user.role = UserRole.ADMIN
                    existing_user.is_active = True
                    await session.commit()
                    print(f"\n✅ Пользователь {email} теперь администратор!")
                return
            
            # Создаём нового администратора
            admin_user = User(
                email=email,
                password_hash=hash_password(password),
                full_name=full_name,
                role=UserRole.ADMIN,
                is_active=True
            )
            
            session.add(admin_user)
            await session.commit()
            await session.refresh(admin_user)
            
            print("\n" + "=" * 60)
            print("✅ Администратор успешно создан!")
            print("=" * 60)
            print(f"\n📧 Email: {admin_user.email}")
            print(f"👤 Имя: {admin_user.full_name}")
            print(f"🔑 Роль: {admin_user.role.value}")
            print(f"🆔 ID: {admin_user.id}")
            print(f"\n🔐 Пароль: [скрыт]")
            print("\n💡 Используйте эти данные для входа в систему")
            print("=" * 60)
            
        except Exception as e:
            print(f"\n❌ Ошибка при создании администратора: {e}")
            await session.rollback()
        finally:
            await engine.dispose()


async def list_users():
    """
    Показывает список всех пользователей
    """
    print("\n" + "=" * 60)
    print("👥 Список пользователей")
    print("=" * 60)
    
    ASYNC_DATABASE_URL = settings.DATABASE_URL.replace(
        "postgresql://", "postgresql+asyncpg://"
    )
    
    engine = create_async_engine(ASYNC_DATABASE_URL, echo=False)
    AsyncSessionLocal = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False
    )
    
    async with AsyncSessionLocal() as session:
        try:
            from sqlalchemy import select
            result = await session.execute(
                select(User).order_by(User.created_at.desc())
            )
            users = result.scalars().all()
            
            if not users:
                print("\n⚠️  Пользователей не найдено")
            else:
                print(f"\nВсего пользователей: {len(users)}\n")
                for user in users:
                    status = "✅" if user.is_active else "❌"
                    role_icon = "👑" if user.role == UserRole.ADMIN else "👤"
                    print(f"{status} {role_icon} {user.email}")
                    print(f"   Имя: {user.full_name or 'не указано'}")
                    print(f"   Роль: {user.role.value}")
                    print(f"   ID: {user.id}")
                    print(f"   Создан: {user.created_at.strftime('%Y-%m-%d %H:%M:%S')}")
                    print()
            
        except Exception as e:
            print(f"\n❌ Ошибка: {e}")
        finally:
            await engine.dispose()


async def main():
    """
    Главная функция
    """
    print("\n🚀 Утилита управления пользователями\n")
    print("1. Создать администратора")
    print("2. Показать список пользователей")
    print("3. Выход\n")
    
    choice = input("Выберите действие (1-3): ").strip()
    
    if choice == "1":
        await create_admin_user()
    elif choice == "2":
        await list_users()
    elif choice == "3":
        print("\n👋 До свидания!")
    else:
        print("\n❌ Неверный выбор!")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Прервано пользователем")