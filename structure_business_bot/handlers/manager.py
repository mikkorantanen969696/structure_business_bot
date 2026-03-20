from __future__ import annotations

from aiogram import F, Router
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, FSInputFile, Message
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from structure_business_bot.config import Settings
from structure_business_bot.models import Order, OrderStatus, User, UserRole
from structure_business_bot.services.invoices import InvoiceData, build_invoice_pdf
from structure_business_bot.states import InvoiceFlow

router = Router()


async def _get_user(session: AsyncSession, tg_id: int) -> User | None:
    return (await session.execute(select(User).where(User.tg_id == tg_id))).scalar_one_or_none()


def _is_manager_or_admin(user: User | None) -> bool:
    return bool(user and user.is_active and user.role in (UserRole.manager, UserRole.admin))


@router.callback_query(F.data == "manager:stats")
async def manager_stats(call: CallbackQuery, session: AsyncSession) -> None:
    user = await _get_user(session, call.from_user.id)
    if not _is_manager_or_admin(user) or user is None:
        await call.answer("Нет доступа", show_alert=True)
        return

    q = select(Order.status, func.count()).where(Order.created_by_user_id == user.id).group_by(Order.status)
    rows = (await session.execute(q)).all()
    counts = {s.value: c for s, c in rows}

    await call.message.answer(
        "📊 *Моя статистика*\n"
        f"Открыто: *{counts.get(OrderStatus.open.value, 0)}*\n"
        f"Назначено: *{counts.get(OrderStatus.assigned.value, 0)}*\n"
        f"В работе: *{counts.get(OrderStatus.in_progress.value, 0)}*\n"
        f"Завершено: *{counts.get(OrderStatus.done.value, 0)}*\n"
        f"Отменено: *{counts.get(OrderStatus.canceled.value, 0)}*\n",
        parse_mode=ParseMode.MARKDOWN,
    )
    await call.answer()


@router.callback_query(F.data == "invoice:start")
async def invoice_start(call: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    user = await _get_user(session, call.from_user.id)
    if not _is_manager_or_admin(user):
        await call.answer("Нет доступа", show_alert=True)
        return

    await state.set_state(InvoiceFlow.waiting_params)
    await call.message.answer(
        "Введите параметры счета одной строкой:\n"
        "`ORDER_ID AMOUNT_RUB ФИО_плательщика`\n\n"
        "Пример: `12 3500 Иванов Иван`",
        parse_mode=ParseMode.MARKDOWN,
    )
    await call.answer()


@router.message(InvoiceFlow.waiting_params)
async def invoice_params(message: Message, state: FSMContext, session: AsyncSession, settings: Settings) -> None:
    user = await _get_user(session, message.from_user.id)
    if not _is_manager_or_admin(user) or user is None:
        await message.answer("⛔ Нет доступа.")
        await state.clear()
        return

    parts = (message.text or "").strip().split()
    if len(parts) < 3:
        await message.answer("Не понял. Нужно: `ORDER_ID AMOUNT_RUB ФИО`.", parse_mode=ParseMode.MARKDOWN)
        return

    try:
        order_id = int(parts[0])
        amount = int(parts[1])
    except ValueError:
        await message.answer("ORDER_ID и AMOUNT должны быть числами.")
        return

    payer = " ".join(parts[2:]).strip()

    order = (await session.execute(select(Order).where(Order.id == order_id))).scalar_one_or_none()
    if order is None:
        await message.answer("Заказ не найден.")
        return

    if user.role == UserRole.manager and order.created_by_user_id != user.id:
        await message.answer("⛔ Вы не можете выставлять счет по чужому заказу.")
        return

    pdf_path = build_invoice_pdf(
        out_dir=settings.pdf_path,
        data=InvoiceData(
            order_id=order.id,
            amount_rub=amount,
            payer=payer,
            purpose="Услуги клининга",
            requisites_text=settings.company_requisites,
        ),
    )

    await state.clear()
    await message.answer_document(
        FSInputFile(str(pdf_path)),
        caption=f"🧾 Счет для заказа №{order.id} на {amount} ₽",
    )
