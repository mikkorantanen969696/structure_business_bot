from __future__ import annotations

from aiogram.types import Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from structure_business_bot.models import AuthCode, User, UserRole


async def get_or_create_user(session: AsyncSession, message: Message) -> User:
    tg_id = message.from_user.id
    user = (await session.execute(select(User).where(User.tg_id == tg_id))).scalar_one_or_none()
    if user is None:
        user = User(
            tg_id=tg_id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
            role=None,
            is_active=True,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user

    changed = False
    if user.username != message.from_user.username:
        user.username = message.from_user.username
        changed = True
    if user.full_name != message.from_user.full_name:
        user.full_name = message.from_user.full_name
        changed = True
    if changed:
        await session.commit()
    return user


async def bind_by_code(session: AsyncSession, user: User, code: str) -> tuple[bool, str]:
    ac = (await session.execute(select(AuthCode).where(AuthCode.code == code))).scalar_one_or_none()
    if ac is None or not ac.is_active:
        return False, "Неверный пароль или он отключен."
    if ac.bound_user_id is not None and ac.bound_user_id != user.id:
        return False, "Пароль уже привязан к другому аккаунту."
    if not user.is_active:
        return False, "Ваш доступ отключен."

    user.role = ac.role
    ac.bound_user_id = user.id
    await session.commit()
    return True, user.role.value


async def set_user_role(session: AsyncSession, user: User, role: UserRole) -> None:
    user.role = role
    user.is_active = True
    await session.commit()


async def disable_user(session: AsyncSession, user: User) -> None:
    user.is_active = False
    await session.commit()
