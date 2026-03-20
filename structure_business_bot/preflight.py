from __future__ import annotations

from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError

from structure_business_bot.auth_secrets import SEED_CODES
from structure_business_bot.config import load_settings
from structure_business_bot.db import create_engine, create_sessionmaker
from structure_business_bot.migrations import create_tables
from structure_business_bot.models import AuthCode, UserRole


class PreflightError(RuntimeError):
    pass


async def run_preflight() -> None:
    try:
        settings = load_settings()
    except ValidationError as exc:
        raise PreflightError(f"Проблема с .env/настройками: {exc}") from exc
    except Exception as exc:  # noqa: BLE001
        raise PreflightError(f"Не удалось загрузить настройки из .env: {exc}") from exc

    errors: list[str] = []

    if not settings.bot_token or ":" not in settings.bot_token:
        errors.append("BOT_TOKEN: не задан или выглядит некорректно.")

    db_name = make_url(settings.database_url).database
    if db_name != "structure_business_bot":
        errors.append(f"DATABASE_URL: база должна быть `structure_business_bot`, сейчас: `{db_name}`")

    if settings.forum_chat_id >= 0:
        errors.append("FORUM_CHAT_ID: должен быть отрицательным chat_id супергруппы (обычно начинается с -100...).")

    for key, info in settings.city_map().items():
        thread_id = int(info["thread_id"])
        if thread_id <= 0:
            errors.append(f"CITY_*_THREAD_ID: неверный thread_id для `{key}` (должен быть > 0).")

    for dir_path in [settings.photos_path, settings.pdf_path, str(Path(settings.log_file).parent)]:
        try:
            Path(dir_path).mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            errors.append(f"Папка `{dir_path}`: не удалось создать ({exc}).")

    if errors:
        raise PreflightError("\n".join(errors))

    engine = create_engine(settings)
    sessionmaker = create_sessionmaker(engine)

    try:
        async with engine.begin() as conn:
            await conn.execute(text("select 1"))
    except Exception as exc:  # noqa: BLE001
        raise PreflightError(f"База данных недоступна по DATABASE_URL: {exc}") from exc

    await create_tables(engine)

    async with sessionmaker() as session:
        for sc in SEED_CODES:
            role = UserRole.admin if sc.role == "admin" else UserRole.manager
            exists = await session.execute(text("select id from auth_codes where code=:c"), {"c": sc.code})
            if exists.first() is None:
                session.add(AuthCode(code=sc.code, role=role, is_active=True))
        try:
            await session.commit()
        except DBAPIError as exc:
            raise PreflightError(
                "Ошибка при инициализации БД. Похоже, база уже содержит старую схему/типы. "
                "Решение: используйте чистую БД `structure_business_bot` ИЛИ сбросьте схему: "
                "`DROP SCHEMA public CASCADE; CREATE SCHEMA public;` (ОСТОРОЖНО: удалит все данные).\n\n"
                f"Текст ошибки: {exc}"
            ) from exc

    await engine.dispose()
