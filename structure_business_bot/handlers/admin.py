from __future__ import annotations

from aiogram import F, Router
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from structure_business_bot.keyboards import choose_manager_code_kb, users_list_kb
from structure_business_bot.models import AuthCode, User, UserRole
from structure_business_bot.services.export import export_db_as_json
from structure_business_bot.services.users import disable_user, set_user_role
from structure_business_bot.states import AddUserFlow

router = Router()


async def _require_admin(session: AsyncSession, tg_id: int) -> User | None:
    user = (await session.execute(select(User).where(User.tg_id == tg_id))).scalar_one_or_none()
    if user is None or not user.is_active or user.role != UserRole.admin:
        return None
    return user


@router.callback_query(F.data == "admin:stats")
async def admin_stats(call: CallbackQuery, session: AsyncSession) -> None:
    if await _require_admin(session, call.from_user.id) is None:
        await call.answer("Нет доступа", show_alert=True)
        return

    total_users = (await session.execute(select(User))).scalars().all()
    managers = [u for u in total_users if u.role == UserRole.manager and u.is_active]
    cleaners = [u for u in total_users if u.role == UserRole.cleaner and u.is_active]
    admins = [u for u in total_users if u.role == UserRole.admin and u.is_active]

    await call.message.answer(
        "📊 *Статистика (сводка)*\n"
        f"Админы: *{len(admins)}*\n"
        f"Менеджеры: *{len(managers)}*\n"
        f"Клинеры: *{len(cleaners)}*\n",
        parse_mode=ParseMode.MARKDOWN,
    )
    await call.answer()


@router.callback_query(F.data == "admin:export_json")
async def admin_export_json(call: CallbackQuery, session: AsyncSession) -> None:
    if await _require_admin(session, call.from_user.id) is None:
        await call.answer("Нет доступа", show_alert=True)
        return

    content = await export_db_as_json(session)
    doc = BufferedInputFile(content, filename="db_export.json")
    await call.message.answer_document(doc, caption="📦 Выгрузка БД (JSON)")
    await call.answer()


@router.callback_query(F.data == "admin:add_manager")
async def admin_add_manager(call: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    if await _require_admin(session, call.from_user.id) is None:
        await call.answer("Нет доступа", show_alert=True)
        return
    await state.set_state(AddUserFlow.waiting_identifier)
    await state.update_data(target_role="manager")
    await call.message.answer(
        "Введите `@username` или `telegram_id` менеджера (он должен нажать /start у бота заранее).",
        parse_mode=ParseMode.MARKDOWN,
    )
    await call.answer()


@router.callback_query(F.data == "admin:add_cleaner")
async def admin_add_cleaner(call: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    if await _require_admin(session, call.from_user.id) is None:
        await call.answer("Нет доступа", show_alert=True)
        return
    await state.set_state(AddUserFlow.waiting_identifier)
    await state.update_data(target_role="cleaner")
    await call.message.answer(
        "Введите `@username` или `telegram_id` клинера (он должен нажать /start у бота заранее).",
        parse_mode=ParseMode.MARKDOWN,
    )
    await call.answer()


@router.message(AddUserFlow.waiting_identifier)
async def admin_add_user_identifier(message: Message, state: FSMContext, session: AsyncSession) -> None:
    admin = await _require_admin(session, message.from_user.id)
    if admin is None:
        await message.answer("⛔ Нет доступа.")
        await state.clear()
        return

    data = await state.get_data()
    target_role = data.get("target_role")
    raw = (message.text or "").strip()
    if not raw:
        await message.answer("Введите `@username` или `telegram_id`.", parse_mode=ParseMode.MARKDOWN)
        return

    if raw.lstrip("@").isdigit():
        stmt = select(User).where(User.tg_id == int(raw.lstrip("@")))
    else:
        username = raw.lstrip("@")
        stmt = select(User).where(User.username == username)

    target = (await session.execute(stmt)).scalar_one_or_none()
    if target is None:
        await message.answer("⛔ Пользователь не найден. Пусть сначала нажмет /start у бота.")
        return

    if target_role == "cleaner":
        await set_user_role(session, target, UserRole.cleaner)
        await state.clear()
        await message.answer(f"✅ Клинер добавлен: @{target.username or target.tg_id}")
        try:
            await message.bot.send_message(target.tg_id, "✅ Вам выдана роль *клинер*. Нажмите /start.", parse_mode=ParseMode.MARKDOWN)
        except Exception:
            pass
        return

    if target_role == "manager":
        await state.update_data(target_user_id=target.id)
        await state.set_state(AddUserFlow.waiting_manager_code)
        codes = (
            (
                await session.execute(
                    select(AuthCode).where(
                        AuthCode.role == UserRole.manager,
                        AuthCode.is_active.is_(True),
                        AuthCode.bound_user_id.is_(None),
                    )
                )
            )
            .scalars()
            .all()
        )
        if not codes:
            await message.answer("⛔ Нет свободных паролей менеджера (все 5 уже заняты).")
            await state.clear()
            return
        await message.answer("Выберите пароль для менеджера:", reply_markup=choose_manager_code_kb([c.code for c in codes]))
        return

    await message.answer("⛔ Неизвестная роль.")
    await state.clear()


@router.callback_query(AddUserFlow.waiting_manager_code, F.data.startswith("mgrcode:"))
async def admin_assign_manager_code(call: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    if await _require_admin(session, call.from_user.id) is None:
        await call.answer("Нет доступа", show_alert=True)
        await state.clear()
        return

    code = call.data.split(":", 1)[1]
    data = await state.get_data()
    target_user_id = data.get("target_user_id")
    if not target_user_id:
        await call.answer("Сессия устарела", show_alert=True)
        await state.clear()
        return

    target = (await session.execute(select(User).where(User.id == int(target_user_id)))).scalar_one()
    ac = (await session.execute(select(AuthCode).where(AuthCode.code == code))).scalar_one_or_none()
    if ac is None or ac.bound_user_id is not None or not ac.is_active:
        await call.answer("Пароль недоступен", show_alert=True)
        return

    ac.bound_user_id = target.id
    target.role = UserRole.manager
    target.is_active = True
    await session.commit()
    await state.clear()

    await call.message.answer(
        f"✅ Менеджер добавлен: @{target.username or target.tg_id}\nПароль: `{code}`",
        parse_mode=ParseMode.MARKDOWN,
    )
    try:
        await call.bot.send_message(
            target.tg_id,
            f"✅ Вам выдана роль *менеджер*.\nПароль для входа: `{code}`\n\nНажмите /start и «Войти».",
            parse_mode=ParseMode.MARKDOWN,
        )
    except Exception:
        pass
    await call.answer()


@router.callback_query(F.data == "admin:disable_manager")
async def admin_disable_manager(call: CallbackQuery, session: AsyncSession) -> None:
    if await _require_admin(session, call.from_user.id) is None:
        await call.answer("Нет доступа", show_alert=True)
        return

    managers = (await session.execute(select(User).where(User.role == UserRole.manager))).scalars().all()
    if not managers:
        await call.message.answer("Менеджеров нет.")
        await call.answer()
        return

    await call.message.answer("Выберите менеджера для отключения:", reply_markup=users_list_kb("disablemgr", managers))
    await call.answer()


@router.callback_query(F.data.startswith("disablemgr:"))
async def admin_disable_manager_pick(call: CallbackQuery, session: AsyncSession) -> None:
    if await _require_admin(session, call.from_user.id) is None:
        await call.answer("Нет доступа", show_alert=True)
        return

    user_id = int(call.data.split(":", 1)[1])
    target = (await session.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if target is None:
        await call.answer("Не найден", show_alert=True)
        return

    await disable_user(session, target)

    ac = (await session.execute(select(AuthCode).where(AuthCode.bound_user_id == target.id))).scalar_one_or_none()
    if ac is not None:
        ac.bound_user_id = None
        await session.commit()

    await call.message.answer(f"✅ Менеджер отключен: @{target.username or target.tg_id}")
    await call.answer()
