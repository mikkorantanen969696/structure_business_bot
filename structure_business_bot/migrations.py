from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncEngine

from structure_business_bot.models import Base


async def create_tables(engine: AsyncEngine) -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

