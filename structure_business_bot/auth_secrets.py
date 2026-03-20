from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SeedCode:
    code: str
    role: str  # "admin" | "manager"


# Требование: 2 администратора и 5 менеджеров — пароли в коде.
# При первом вводе код привязывается к Telegram-аккаунту (1 код -> 1 человек).
SEED_CODES: list[SeedCode] = [
    SeedCode(code="ADMIN-1111", role="admin"),
    SeedCode(code="ADMIN-2222", role="admin"),
    SeedCode(code="MANAGER-1001", role="manager"),
    SeedCode(code="MANAGER-1002", role="manager"),
    SeedCode(code="MANAGER-1003", role="manager"),
    SeedCode(code="MANAGER-1004", role="manager"),
    SeedCode(code="MANAGER-1005", role="manager"),
]

