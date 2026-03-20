## Structure Business Bot (клининг) — MVP

Бот для супергруппы с темами (по городам): менеджеры создают заявки, клинеры берут их через кнопку в теме города, после чего клинер загружает фото «до/после» в личку боту. Администратор управляет доступами и смотрит статистику/выгрузки.

## Быстрый старт (локально)

1) Установить зависимости:

`python -m pip install -r requirements.txt`

2) Заполнить `.env` (файл в репозитории уже есть, он в `.gitignore`).

3) Запуск (с preflight-проверками):

`python start.py`

## Важно про права (пароли)

По требованию проекта пароли для 2 администраторов и 5 менеджеров «зашиты» в коде и при первом входе привязываются к Telegram-аккаунту (один пароль → один человек). Админ может отвязать/отключить пользователя.

## Пример файла .env — не удалять !!!

<!-- 
BOT_TOKEN=8339584939:AAGiiCL_MG3UbfIVPrkqF2Q4lg6vwbexcrw
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/structure_business_bot
ADMIN_TELEGRAM_ID=864433722
ADMIN_USERNAME=admin
PHOTOS_PATH=./photos
PDF_PATH=./pdfs
LOG_LEVEL=INFO
LOG_FILE=./logs/bot.log
DEBUG=False
ENVIRONMENT=production
-->

<!--
Ссылки на темы (города) в супергруппе (форум):
Пермь = https://t.me/c/3789946316/22
Воронеж = https://t.me/c/3789946316/20
Краснодар = https://t.me/c/3789946316/18
Красноярск = https://t.me/c/3789946316/16
Омск = https://t.me/c/3789946316/14
Челябинск = https://t.me/c/3789946316/12
Ростов-на-Дону = https://t.me/c/3789946316/10
Новосибирск = https://t.me/c/3789946316/8
Казань = https://t.me/c/3789946316/6
Уфа = https://t.me/c/3789946316/2
General = https://t.me/c/3789946316/1
-->
