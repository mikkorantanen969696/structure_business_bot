from __future__ import annotations

from dataclasses import dataclass

from aiogram.types import InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from structure_business_bot.models import User


@dataclass(frozen=True)
class Cb:
    prefix: str
    value: str

    def pack(self) -> str:
        return f"{self.prefix}:{self.value}"

    @staticmethod
    def unpack(data: str) -> "Cb":
        prefix, value = data.split(":", 1)
        return Cb(prefix=prefix, value=value)


def main_menu_unknown() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🔐 Войти (пароль)", callback_data=Cb("menu", "login").pack())
    kb.button(text="🙋 Я клинер (запрос доступа)", callback_data=Cb("menu", "cleaner_request").pack())
    kb.adjust(1)
    return kb.as_markup()


def menu_admin() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="➕ Добавить менеджера", callback_data=Cb("admin", "add_manager").pack())
    kb.button(text="➖ Удалить/отключить менеджера", callback_data=Cb("admin", "disable_manager").pack())
    kb.button(text="➕ Добавить клинера", callback_data=Cb("admin", "add_cleaner").pack())
    kb.button(text="📦 Выгрузка БД (JSON)", callback_data=Cb("admin", "export_json").pack())
    kb.button(text="📊 Статистика", callback_data=Cb("admin", "stats").pack())
    kb.button(text="🧾 Создать заявку", callback_data=Cb("order", "create").pack())
    kb.button(text="🧾 Счет PDF", callback_data="invoice:start")
    kb.adjust(1)
    return kb.as_markup()


def menu_manager() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🧾 Создать заявку", callback_data=Cb("order", "create").pack())
    kb.button(text="🧾 Счет PDF", callback_data="invoice:start")
    kb.button(text="📊 Моя статистика", callback_data=Cb("manager", "stats").pack())
    kb.adjust(1)
    return kb.as_markup()


def menu_cleaner() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="📷 Загрузить фото ДО", callback_data=Cb("cleaner", "upload_before").pack())
    kb.button(text="📷 Загрузить фото ПОСЛЕ", callback_data=Cb("cleaner", "upload_after").pack())
    kb.button(text="✅ Завершить заказ", callback_data=Cb("cleaner", "finish").pack())
    kb.adjust(1)
    return kb.as_markup()


def order_take_kb(order_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="🙋 Взять заказ", callback_data=Cb("order_take", str(order_id)).pack())
    return kb.as_markup()


def cities_kb(city_map: dict[str, dict]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for key, info in city_map.items():
        kb.button(text=str(info["title"]), callback_data=f"city:{key}")
    kb.adjust(2)
    return kb.as_markup()


def yn_kb(tag: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.button(text="✅ Да", callback_data=f"yn:{tag}:1")
    kb.button(text="❌ Нет", callback_data=f"yn:{tag}:0")
    kb.adjust(2)
    return kb.as_markup()


def choose_manager_code_kb(codes: list[str]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for c in codes:
        kb.button(text=c, callback_data=f"mgrcode:{c}")
    kb.adjust(1)
    return kb.as_markup()


def users_list_kb(prefix: str, users: list[User]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for u in users:
        label = f"@{u.username}" if u.username else str(u.tg_id)
        if not u.is_active:
            label += " (off)"
        kb.button(text=label, callback_data=f"{prefix}:{u.id}")
    kb.adjust(1)
    return kb.as_markup()
