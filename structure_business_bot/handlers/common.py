from __future__ import annotations

from aiogram import F, Router
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from structure_business_bot.keyboards import main_menu_unknown, menu_admin, menu_cleaner, menu_manager
from structure_business_bot.models import User, UserRole
from structure_business_bot.services.users import get_or_create_user
from structure_business_bot.states import LoginFlow

router = Router()


def _menu_for(user: User):
    if not user.is_active:
        return None, "⛔ Ваш доступ отключен администратором."
    if user.role == UserRole.admin:
        return menu_admin(), "👑 Админ-панель:"
    if user.role == UserRole.manager:
        return menu_manager(), "🧑‍💼 Панель менеджера:"
    if user.role == UserRole.cleaner:
        return menu_cleaner(), "🧹 Панель клинера:"
    return main_menu_unknown(), (
        "Привет! Я бот для заявок клининга.\n\n"
        "🔐 Для админа/менеджера нажмите «Войти» и введите пароль.\n"
        "🧹 Для клинера — попросите доступ у админа."
    )


@router.message(F.text == "/start")
async def start_cmd(message: Message, session: AsyncSession) -> None:
    user = await get_or_create_user(session, message)
    kb, text = _menu_for(user)
    await message.answer(text, reply_markup=kb, parse_mode=ParseMode.MARKDOWN)


@router.callback_query(F.data.startswith("menu:login"))
async def login_click(call: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(LoginFlow.waiting_password)
    await call.message.answer("Введите пароль (админ/менеджер):")
    await call.answer()


@router.message(LoginFlow.waiting_password)
async def login_password(message: Message, session: AsyncSession, state: FSMContext) -> None:
    from structure_business_bot.services.users import bind_by_code

    code = (message.text or "").strip()
    user = await get_or_create_user(session, message)
    ok, role_or_err = await bind_by_code(session, user=user, code=code)
    if not ok:
        await message.answer(f"⛔ {role_or_err}\n\nПопробуйте еще раз или нажмите /start.")
        return

    await state.clear()
    kb, text = _menu_for(user)
    await message.answer(
        f"✅ Успешный вход как *{role_or_err}*.\n\n{text}",
        reply_markup=kb,
        parse_mode=ParseMode.MARKDOWN,
    )


@router.callback_query(F.data.startswith("menu:cleaner_request"))
async def cleaner_request(call: CallbackQuery, session: AsyncSession) -> None:
    admins = (
        (await session.execute(select(User).where(User.role == UserRole.admin, User.is_active.is_(True))))
        .scalars()
        .all()
    )
    for a in admins:
        try:
            await call.bot.send_message(a.tg_id, f"🙋 Запрос доступа клинера от @{call.from_user.username or call.from_user.id}")
        except Exception:
            pass
    await call.message.answer("✅ Запрос отправлен администратору. Дождитесь подтверждения.")
    await call.answer()
