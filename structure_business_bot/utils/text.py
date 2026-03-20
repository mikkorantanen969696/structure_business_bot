from __future__ import annotations

from datetime import datetime

from structure_business_bot.models import Order


def format_order_public(order: Order) -> str:
    dt = "не указано" if order.scheduled_at is None else order.scheduled_at.strftime("%Y-%m-%d %H:%M")
    price = "не указана" if order.price_rub is None else f"{order.price_rub} ₽"
    return (
        "🧾 *Новая заявка*\n"
        f"Город: *{order.city_title}*\n"
        f"Адрес: `{order.address}`\n"
        f"Дата/время: *{dt}*\n"
        f"Тип: *{order.cleaning_type}*\n"
        f"Оборудование на месте: *{'да' if order.has_equipment else 'нет'}*\n"
        f"Средства на месте: *{'да' if order.has_supplies else 'нет'}*\n"
        f"Цена: *{price}*\n"
        + (f"\nКомментарий: {order.notes}" if order.notes else "")
    )


def format_order_private(order: Order) -> str:
    dt = "не указано" if order.scheduled_at is None else order.scheduled_at.strftime("%Y-%m-%d %H:%M")
    price = "не указана" if order.price_rub is None else f"{order.price_rub} ₽"
    return (
        "🧾 *Детали заказа*\n"
        f"ID: *{order.id}*\n"
        f"Город: *{order.city_title}*\n"
        f"Адрес: `{order.address}`\n"
        f"Клиент: *{order.client_name}* ({order.client_phone})\n"
        f"Дата/время: *{dt}*\n"
        f"Тип: *{order.cleaning_type}*\n"
        f"Оборудование на месте: *{'да' if order.has_equipment else 'нет'}*\n"
        f"Средства на месте: *{'да' if order.has_supplies else 'нет'}*\n"
        f"Цена: *{price}*\n"
        + (f"\nКомментарий: {order.notes}" if order.notes else "")
    )

