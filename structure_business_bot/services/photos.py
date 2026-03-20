from __future__ import annotations

from pathlib import Path

from aiogram import Bot
from aiogram.types import PhotoSize


async def download_photo(bot: Bot, photo: PhotoSize, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    file = await bot.get_file(photo.file_id)
    await bot.download_file(file.file_path, destination=out_path)

