from __future__ import annotations

from datetime import datetime

from aiogram import F, Router
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from structure_business_bot.config import Settings
from structure_business_bot.keyboards import Cb, cities_kb, order_take_kb, yn_kb
from structure_business_bot.models import Order, OrderStatus, User, UserRole
from structure_business_bot.states import OrderCreateFlow
from structure_business_bot.utils.text import format_order_private, format_order_public

router = Router()


def _parse_dt(text: str) -> datetime | None:
    t = text.strip()
    if not t or t.lower() in {"-", "пропустить", "skip"}:
        return None
    try:
        return datetime.strptime(t, "%Y-%m-%d %H:%M")
    except ValueError:
        return None


async def _require_creator(session: AsyncSession, tg_id: int) -> User | None:
    user = (await session.execute(select(User).where(User.tg_id == tg_id))).scalar_one_or_none()
    if user is None or not user.is_active or user.role not in (UserRole.manager, UserRole.admin):
        return None
    return user


@router.callback_query(F.data == "order:create")
async def order_create_start(call: CallbackQuery, state: FSMContext, session: AsyncSession, settings: Settings) -> None:
    user = await _require_creator(session, call.from_user.id)
    if user is None:
        await call.answer("Нет доступа", show_alert=True)
        return

    await state.clear()
    await state.set_state(OrderCreateFlow.waiting_city)
    await call.message.answer("Выберите город (тему):", reply_markup=cities_kb(settings.city_map()))
    await call.answer()


@router.callback_query(OrderCreateFlow.waiting_city, F.data.startswith("city:"))
async def order_city_pick(call: CallbackQuery, state: FSMContext, settings: Settings) -> None:
    city_key = call.data.split(":", 1)[1]
    city = settings.city_map().get(city_key)
    if not city:
        await call.answer("Неизвестный город", show_alert=True)
        return

    await state.update_data(city_key=city_key, city_title=city["title"], forum_thread_id=city["thread_id"])
    await state.set_state(OrderCreateFlow.waiting_address)
    await call.message.answer("Введите адрес:")
    await call.answer()


@router.message(OrderCreateFlow.waiting_address)
async def order_address(message: Message, state: FSMContext) -> None:
    txt = (message.text or "").strip()
    if len(txt) < 3:
        await message.answer("Адрес слишком короткий. Повторите.")
        return
    await state.update_data(address=txt)
    await state.set_state(OrderCreateFlow.waiting_client_name)
    await message.answer("Имя клиента:")


@router.message(OrderCreateFlow.waiting_client_name)
async def order_client_name(message: Message, state: FSMContext) -> None:
    txt = (message.text or "").strip()
    if len(txt) < 2:
        await message.answer("Слишком коротко. Повторите.")
        return
    await state.update_data(client_name=txt)
    await state.set_state(OrderCreateFlow.waiting_client_phone)
    await message.answer("Телефон клиента (как есть):")


@router.message(OrderCreateFlow.waiting_client_phone)
async def order_client_phone(message: Message, state: FSMContext) -> None:
    txt = (message.text or "").strip()
    if len(txt) < 5:
        await message.answer("Слишком коротко. Повторите.")
        return
    await state.update_data(client_phone=txt)
    await state.set_state(OrderCreateFlow.waiting_datetime)
    await message.answer("Дата/время (формат `YYYY-MM-DD HH:MM`) или `пропустить`:", parse_mode=ParseMode.MARKDOWN)


@router.message(OrderCreateFlow.waiting_datetime)
async def order_datetime(message: Message, state: FSMContext) -> None:
    dt = _parse_dt(message.text or "")
    if (message.text or "").strip().lower() not in {"пропустить", "skip", "-"} and dt is None:
        await message.answer("Не понял дату. Пример: `2026-03-21 14:30` или `пропустить`.", parse_mode=ParseMode.MARKDOWN)
        return
    await state.update_data(scheduled_at=dt)
    await state.set_state(OrderCreateFlow.waiting_cleaning_type)
    await message.answer("Тип уборки (например: поддерживающая/генеральная/после ремонта):")


@router.message(OrderCreateFlow.waiting_cleaning_type)
async def order_cleaning_type(message: Message, state: FSMContext) -> None:
    txt = (message.text or "").strip()
    if len(txt) < 2:
        await message.answer("Слишком коротко. Повторите.")
        return
    await state.update_data(cleaning_type=txt)
    await state.set_state(OrderCreateFlow.waiting_equipment)
    await message.answer("Есть оборудование на месте?", reply_markup=yn_kb("equip"))


@router.callback_query(OrderCreateFlow.waiting_equipment, F.data.startswith("yn:equip:"))
async def order_equipment(call: CallbackQuery, state: FSMContext) -> None:
    val = call.data.split(":", 2)[2]
    await state.update_data(has_equipment=(val == "1"))
    await state.set_state(OrderCreateFlow.waiting_supplies)
    await call.message.answer("Есть средства/химия на месте?", reply_markup=yn_kb("sup"))
    await call.answer()


@router.callback_query(OrderCreateFlow.waiting_supplies, F.data.startswith("yn:sup:"))
async def order_supplies(call: CallbackQuery, state: FSMContext) -> None:
    val = call.data.split(":", 2)[2]
    await state.update_data(has_supplies=(val == "1"))
    await state.set_state(OrderCreateFlow.waiting_price)
    await call.message.answer("Цена (руб) или `пропустить`:")
    await call.answer()


@router.message(OrderCreateFlow.waiting_price)
async def order_price(message: Message, state: FSMContext) -> None:
    txt = (message.text or "").strip().lower()
    if txt in {"пропустить", "skip", "-"}:
        await state.update_data(price_rub=None)
    else:
        try:
            price = int(txt)
        except ValueError:
            await message.answer("Введите число (руб) или `пропустить`.")
            return
        await state.update_data(price_rub=price)

    await state.set_state(OrderCreateFlow.waiting_notes)
    await message.answer("Комментарий/примечания (или `-`):")


@router.message(OrderCreateFlow.waiting_notes)
async def order_notes(message: Message, state: FSMContext, session: AsyncSession, settings: Settings) -> None:
    creator = await _require_creator(session, message.from_user.id)
    if creator is None:
        await message.answer("⛔ Нет доступа.")
        await state.clear()
        return

    txt = (message.text or "").strip()
    notes = None if txt in {"-", "пропустить", "skip", ""} else txt

    data = await state.get_data()
    order = Order(
        status=OrderStatus.open,
        city_key=data["city_key"],
        city_title=data["city_title"],
        forum_chat_id=settings.forum_chat_id,
        forum_thread_id=int(data["forum_thread_id"]),
        address=data["address"],
        client_name=data["client_name"],
        client_phone=data["client_phone"],
        scheduled_at=data.get("scheduled_at"),
        cleaning_type=data["cleaning_type"],
        has_equipment=bool(data.get("has_equipment")),
        has_supplies=bool(data.get("has_supplies")),
        price_rub=data.get("price_rub"),
        notes=notes,
        created_by_user_id=creator.id,
    )
    session.add(order)
    await session.commit()
    await session.refresh(order)

    public_text = format_order_public(order)
    msg = await message.bot.send_message(
        chat_id=settings.forum_chat_id,
        message_thread_id=order.forum_thread_id,
        text=public_text,
        reply_markup=order_take_kb(order.id),
        parse_mode=ParseMode.MARKDOWN,
    )

    order.forum_message_id = msg.message_id
    await session.commit()

    await message.answer("✅ Заявка создана и отправлена в тему города.\n\n" + format_order_private(order), parse_mode=ParseMode.MARKDOWN)
    await state.clear()


@router.callback_query(F.data.startswith("order_take:"))
async def order_take(call: CallbackQuery, session: AsyncSession) -> None:
    order_id = int(call.data.split(":", 1)[1])

    cleaner = (await session.execute(select(User).where(User.tg_id == call.from_user.id))).scalar_one_or_none()
    if cleaner is None or not cleaner.is_active or cleaner.role != UserRole.cleaner:
        await call.answer("Только клинеры могут брать заказы", show_alert=True)
        return

    stmt = (
        select(Order)
        .where(Order.id == order_id)
        .options(selectinload(Order.created_by))
        .with_for_update()
    )
    order = (await session.execute(stmt)).scalar_one_or_none()
    if order is None:
        await call.answer("Заказ не найден", show_alert=True)
        return

    if order.status != OrderStatus.open or order.assigned_cleaner_user_id is not None:
        await call.answer("Заказ уже взят", show_alert=True)
        return

    order.assigned_cleaner_user_id = cleaner.id
    order.status = OrderStatus.assigned
    await session.commit()

    # обновим сообщение в теме (убираем кнопку)
    try:
        await call.message.edit_reply_markup(reply_markup=None)
        await call.message.edit_text(call.message.text + f"\n\n✅ Взят клинером: @{cleaner.username or cleaner.tg_id}")
    except Exception:
        pass

    # уведомим стороны в личку
    manager = order.created_by
    try:
        await call.bot.send_message(
            manager.tg_id,
            "✅ Заявку взяли!\n\n"
            + format_order_private(order)
            + f"\n\nКлинер: @{cleaner.username or cleaner.tg_id} (id {cleaner.tg_id})",
            parse_mode=ParseMode.MARKDOWN,
        )
    except Exception:
        pass

    try:
        await call.bot.send_message(
            cleaner.tg_id,
            "✅ Вы взяли заявку.\n\n"
            + format_order_private(order)
            + f"\n\nМенеджер: @{manager.username or manager.tg_id} (id {manager.tg_id})",
            parse_mode=ParseMode.MARKDOWN,
        )
    except Exception:
        pass

    await call.answer("Заказ закреплен за вами ✅", show_alert=False)
