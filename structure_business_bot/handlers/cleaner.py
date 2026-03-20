from __future__ import annotations

from pathlib import Path

from aiogram import F, Router
from aiogram.enums import ParseMode
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from structure_business_bot.config import Settings
from structure_business_bot.models import Order, OrderPhoto, OrderStatus, PhotoKind, User, UserRole
from structure_business_bot.services.photos import download_photo
from structure_business_bot.states import PhotoUploadFlow
from structure_business_bot.utils.text import format_order_private

router = Router()


async def _require_cleaner(session: AsyncSession, tg_id: int) -> User | None:
    user = (await session.execute(select(User).where(User.tg_id == tg_id))).scalar_one_or_none()
    if user is None or not user.is_active or user.role != UserRole.cleaner:
        return None
    return user


async def _get_active_order(session: AsyncSession, cleaner_user_id: int) -> Order | None:
    stmt = (
        select(Order)
        .where(
            Order.assigned_cleaner_user_id == cleaner_user_id,
            Order.status.in_([OrderStatus.assigned, OrderStatus.in_progress]),
        )
        .order_by(Order.updated_at.desc())
    )
    return (await session.execute(stmt)).scalars().first()


@router.callback_query(F.data == "cleaner:upload_before")
async def upload_before(call: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    cleaner = await _require_cleaner(session, call.from_user.id)
    if cleaner is None:
        await call.answer("Нет доступа", show_alert=True)
        return

    order = await _get_active_order(session, cleaner.id)
    if order is None:
        await call.message.answer("У вас нет активного заказа.")
        await call.answer()
        return

    await state.set_state(PhotoUploadFlow.waiting_photos)
    await state.update_data(order_id=order.id, kind=PhotoKind.before.value)
    await call.message.answer(
        f"📷 Отправляйте фото *ДО* для заказа *{order.id}*.\nКогда закончите — напишите `Готово`.",
        parse_mode=ParseMode.MARKDOWN,
    )
    await call.answer()


@router.callback_query(F.data == "cleaner:upload_after")
async def upload_after(call: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    cleaner = await _require_cleaner(session, call.from_user.id)
    if cleaner is None:
        await call.answer("Нет доступа", show_alert=True)
        return

    order = await _get_active_order(session, cleaner.id)
    if order is None:
        await call.message.answer("У вас нет активного заказа.")
        await call.answer()
        return

    await state.set_state(PhotoUploadFlow.waiting_photos)
    await state.update_data(order_id=order.id, kind=PhotoKind.after.value)
    await call.message.answer(
        f"📷 Отправляйте фото *ПОСЛЕ* для заказа *{order.id}*.\nКогда закончите — напишите `Готово`.",
        parse_mode=ParseMode.MARKDOWN,
    )
    await call.answer()


@router.message(PhotoUploadFlow.waiting_photos, F.text.casefold() == "готово")
async def finish_upload(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("✅ Фото сохранены.")


@router.message(PhotoUploadFlow.waiting_photos, F.photo)
async def receive_photo(message: Message, state: FSMContext, session: AsyncSession, settings: Settings) -> None:
    cleaner = await _require_cleaner(session, message.from_user.id)
    if cleaner is None:
        await message.answer("⛔ Нет доступа.")
        await state.clear()
        return

    data = await state.get_data()
    order_id = int(data.get("order_id") or 0)
    kind = data.get("kind")
    if not order_id or kind not in (PhotoKind.before.value, PhotoKind.after.value):
        await message.answer("Сессия загрузки устарела. Нажмите /start.")
        await state.clear()
        return

    order = (await session.execute(select(Order).where(Order.id == order_id))).scalar_one_or_none()
    if order is None or order.assigned_cleaner_user_id != cleaner.id:
        await message.answer("⛔ Заказ не найден или не принадлежит вам.")
        await state.clear()
        return

    photo = message.photo[-1]
    out_dir = Path(settings.photos_path) / f"order_{order.id}" / kind

    count_stmt = select(func.count()).select_from(OrderPhoto).where(
        OrderPhoto.order_id == order.id,
        OrderPhoto.kind == PhotoKind(kind),
    )
    count = int((await session.execute(count_stmt)).scalar_one())
    out_path = out_dir / f"{count + 1}.jpg"

    await download_photo(message.bot, photo, out_path)

    session.add(OrderPhoto(order_id=order.id, kind=PhotoKind(kind), tg_file_id=photo.file_id, local_path=str(out_path)))
    await session.commit()

    await message.answer("✅ Фото принято.")


@router.callback_query(F.data == "cleaner:finish")
async def cleaner_finish(call: CallbackQuery, session: AsyncSession) -> None:
    cleaner = await _require_cleaner(session, call.from_user.id)
    if cleaner is None:
        await call.answer("Нет доступа", show_alert=True)
        return

    order = await _get_active_order(session, cleaner.id)
    if order is None:
        await call.message.answer("У вас нет активного заказа.")
        await call.answer()
        return

    order.status = OrderStatus.done
    await session.commit()

    await call.message.answer(f"✅ Заказ *{order.id}* завершен.", parse_mode=ParseMode.MARKDOWN)

    mgr = (await session.execute(select(User).where(User.id == order.created_by_user_id))).scalar_one_or_none()
    if mgr is not None:
        try:
            await call.bot.send_message(
                mgr.tg_id,
                "✅ Клинер завершил заказ.\n\n" + format_order_private(order),
                parse_mode=ParseMode.MARKDOWN,
            )
        except Exception:
            pass

    await call.answer()
