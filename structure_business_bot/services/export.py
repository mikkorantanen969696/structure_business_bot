from __future__ import annotations

import json
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def export_db_as_json(session: AsyncSession) -> bytes:
    # Простая выгрузка основных таблиц (без бинарных файлов).
    tables = ["users", "auth_codes", "orders", "order_photos"]
    payload: dict[str, object] = {"exported_at": datetime.utcnow().isoformat() + "Z", "tables": {}}
    for t in tables:
        rows = (await session.execute(text(f"select * from {t}"))).mappings().all()
        payload["tables"][t] = [dict(r) for r in rows]
    return json.dumps(payload, ensure_ascii=False, indent=2, default=str).encode("utf-8")

