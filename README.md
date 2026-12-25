# GiftStars Mini App

Готовый MVP: HTML/CSS/JS Telegram Mini App + FastAPI API + SQLite + aiogram 3.

## Валюта и безопасность
В проекте используются только виртуальные игровые очки. Это не Telegram Stars (XTR), они не покупаются, не выводятся и не обмениваются на деньги. Не подключайте к этому игровому балансу денежные ставки, платежи за шанс/случайный приз или выплаты. Telegram Stars могут использоваться отдельно для разрешённых цифровых товаров и услуг по правилам Telegram.

Сервер проверяет HMAC подпись Telegram `initData` и срок `auth_date`. Клиент не передаёт сумму выигрыша: кейс, рулетка, апгрейд и мины рассчитываются на API. Не доверяйте `initDataUnsafe`.

## Состав
- `frontend/` — интерфейс и `Telegram.WebApp`.
- `backend/main.py` — FastAPI, авторизация, игры, SQLite.
- `backend/bot.py` — aiogram 3, `/start`, меню Web App.
- `backend/.env.example` — настройки.

## Локальный запуск
Python 3.11+.
1. Скопируйте `backend/.env.example` в `backend/.env`, заполните `BOT_TOKEN`.
2. Установите зависимости из `backend`:
   `python -m venv .venv`
   Windows: `.venv\\Scripts\\activate`
   Linux/macOS/Termux: `source .venv/bin/activate`
   `pip install -r requirements.txt`
3. После публикации фронтенда вставьте его HTTPS адрес в `WEBAPP_URL` и `ALLOWED_ORIGINS`.
4. Запустите API: `uvicorn main:app --host 0.0.0.0 --port 8000`
5. В другом терминале запустите бота: `python bot.py`
6. Проверьте API по `/health`. Для игры открывайте сайт именно из Telegram.

## Бесплатный тестовый деплой
Пример связки: Cloudflare Pages (статический фронтенд) + Render (FastAPI). У бесплатных тарифов есть лимиты; Render Free Web Service засыпает после простоя, а локальные файлы теряются при перезапуске/сна/деплое. Поэтому SQLite на Render Free не годится для надёжного постоянного баланса. Для реального публичного использования подключите постоянную БД (например, managed Postgres) и проверьте текущую стоимость/лимиты.

### Фронтенд: Cloudflare Pages
1. Загрузите папку `frontend` в GitHub.
2. Cloudflare Dashboard → Workers & Pages → Create → Pages → Connect to Git.
3. Framework preset: None; Build command пустой; output directory `.`.
4. После деплоя получите `https://...pages.dev`.
5. Откройте `frontend/config.js` и замените `YOUR-BACKEND.onrender.com` на адрес API, затем отправьте commit в GitHub.

### API: Render
1. Загрузите весь проект в GitHub.
2. Render → New → Web Service → выберите репозиторий.
3. Root Directory: `backend`; Runtime: Python.
4. Build command: `pip install -r requirements.txt`
5. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
6. Environment variables:
   - `BOT_TOKEN` — токен BotFather (секрет, никому не показывать)
   - `ALLOWED_ORIGINS` — точный адрес Pages, например `https://giftstars.pages.dev`
   - `DB_PATH` — `giftstars.sqlite3`
   - `START_BALANCE` — `1000`
   - `MAX_BET` — `100`
7. Проверьте `https://ВАШ-API.onrender.com/health`.
8. В `backend/.env` локально добавьте `WEBAPP_URL=https://ВАШ-ФРОНТЕНД.pages.dev`. Запустите `python bot.py` с этими настройками. Polling-бот должен постоянно работать; для 24/7 нужен отдельный постоянно активный хостинг.

### Подключение в Telegram
1. Откройте @BotFather → `/mybots` → GiftStars → Bot Settings → Menu Button → Configure menu button.
2. Укажите HTTPS URL Pages и название `🎮 Играть`.
3. Также можно использовать `/setmenubutton` или настроить Main App в BotFather.
4. Напишите своему боту `/start` и нажмите «Открыть GiftStars».

## API endpoints
- `GET /health`
- `GET /api/me`
- `GET /api/history`
- `POST /api/case/open` — `{"bet":10}`
- `POST /api/roulette/spin` — `{"bet":10}`
- `POST /api/upgrade` — `{"bet":10,"multiplier":2}`
- `POST /api/mines` — `{"bet":10,"mines":5,"picks":[0,1]}`

## Честные ограничения MVP
- Crash пока не включён. Его следует добавить отдельной серверной сессией с серверным временем старта, контрольной точкой и атомарным cashout.
- Mines сейчас принимает выбранный набор клеток за один раунд, а не пошаговую игровую сессию.
- Для публичной эксплуатации добавьте rate limiting, idempotency keys, атомарные игровые сессии, резервное копирование и тесты. SQLite + бесплатный ephemeral backend не подходит для хранения ценных балансов.
- Шансы и коэффициенты являются демонстрационными и не сертифицированы как provably fair.
