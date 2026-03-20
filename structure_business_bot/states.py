from __future__ import annotations

from aiogram.fsm.state import State, StatesGroup


class LoginFlow(StatesGroup):
    waiting_password = State()


class AddUserFlow(StatesGroup):
    waiting_identifier = State()
    waiting_manager_code = State()


class OrderCreateFlow(StatesGroup):
    waiting_city = State()
    waiting_address = State()
    waiting_client_name = State()
    waiting_client_phone = State()
    waiting_datetime = State()
    waiting_cleaning_type = State()
    waiting_equipment = State()
    waiting_supplies = State()
    waiting_price = State()
    waiting_notes = State()


class PhotoUploadFlow(StatesGroup):
    waiting_photos = State()


class InvoiceFlow(StatesGroup):
    waiting_params = State()
