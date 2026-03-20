# Deploy в production (TimeWeb) — инструкция

## 0) Что потребуется от вас

- Сервер/VPS на TimeWeb (Ubuntu/Debian) или любой Linux-хостинг с доступом по SSH
- Доступ к PostgreSQL (локально на VPS или Managed DB)
- Переменные окружения (`.env`) и токен бота

## 1) Подготовка проекта

1. Скопируйте проект на сервер (git clone или загрузка архива).
2. Создайте виртуальное окружение Python 3.11:
   - `python3.11 -m venv venv`
   - `./venv/bin/pip install -r requirements.txt`
3. Заполните `.env` на сервере.

## 2) Запуск (первый раз)

1. Проверьте preflight:
   - `./venv/bin/python preflight.py`
2. Запустите бота:
   - `./venv/bin/python start.py`

## 3) Systemd (рекомендуется)

Создайте unit `/etc/systemd/system/structure_business_bot.service`:

```
[Unit]
Description=Structure Business Bot
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/structure_business_bot
ExecStart=/opt/structure_business_bot/venv/bin/python /opt/structure_business_bot/start.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

Далее:

- `sudo systemctl daemon-reload`
- `sudo systemctl enable --now structure_business_bot`
- `sudo journalctl -u structure_business_bot -f`

## 4) Хранилище фото/пдф

Пути задаются через `.env`:

- `PHOTOS_PATH` — куда сохраняются фото
- `PDF_PATH` — куда сохраняются счета/пдф

Рекомендуется делать бэкап (S3/облако/cron).
