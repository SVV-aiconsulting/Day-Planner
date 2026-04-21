# Telegram Day Planner Bot

Telegram-бот на `Python 3.11+` для недельного планирования распорядка дня:
- создание, просмотр, редактирование событий;
- повторяемость по дням недели;
- проверка конфликтов по времени;
- напоминания с учетом часового пояса;
- еженедельный вопрос о корректировке расписания.

## Технологии

- `aiogram 3.x`
- `SQLite`
- `SQLAlchemy 2.x` (async)
- `APScheduler`
- `python-dotenv`
- `pydantic-settings`
- `pytest`

## Возможности

- Онбординг `/start`: день начала недели, выходные, timezone, напоминания по умолчанию.
- Категории: системные + пользовательские (создание/переименование/удаление при отсутствии активных ссылок).
- Добавление событий `/add`:
  - выбор категории или свое название;
  - время (`07:00`, `7.00`, `07:00-07:30`, `07:00 до 07:30`);
  - повторяемость (один день, будни, выходные, каждый день, набор дней);
  - настройка напоминаний.
- Проверка пересечений и предупреждение о конфликте.
- Просмотр расписания: `/today`, `/tomorrow`, `/week`, `/schedule`.
- Редактирование `/edit`: имя, время, дни, напоминание, удаление, вкл/выкл, копирование на дни.
- Настройки `/settings`: смена параметров, сброс, удаление расписания, управление своими категориями.
- `/cancel` отменяет текущий FSM-сценарий и возвращает в главное меню.

## Структура проекта

```text
telegram_day_planner_bot/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── bot.py
│   ├── texts.py
│   ├── database/
│   │   ├── db.py
│   │   ├── models.py
│   │   └── repositories.py
│   ├── handlers/
│   ├── keyboards/
│   ├── services/
│   ├── utils/
│   └── states/
├── tests/
├── .env.example
├── requirements.txt
├── README.md
└── run.py
```

## Как создать Telegram-бота через BotFather

1. Откройте Telegram и найдите `@BotFather`.
2. Выполните команду `/newbot`.
3. Укажите имя и username бота.
4. BotFather выдаст токен формата `123456789:ABC...`.

## Настройка окружения

1. Перейдите в папку проекта:
   ```bash
   cd telegram_day_planner_bot
   ```
2. Создайте и активируйте виртуальное окружение:
   ```bash
   python -m venv .venv
   # Windows PowerShell
   .\.venv\Scripts\Activate.ps1
   # Linux/Mac
   source .venv/bin/activate
   ```
3. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
4. Создайте `.env` на основе примера:
   ```bash
   copy .env.example .env  # Windows
   # cp .env.example .env  # Linux/Mac
   ```
5. Вставьте ваш токен в `.env`:
   ```env
   BOT_TOKEN=your_real_token
   DATABASE_URL=sqlite+aiosqlite:///planner.db
   ```

## Запуск

```bash
python run.py
```

При первом запуске создаются таблицы SQLite автоматически.

## Запуск тестов

```bash
pytest -q
```

## Команды бота

- `/start`
- `/help`
- `/today`
- `/tomorrow`
- `/week`
- `/schedule`
- `/add`
- `/edit`
- `/settings`
- `/cancel`

## Главное меню

- `📅 Сегодня`
- `🗓 Неделя`
- `➕ Добавить`
- `✏️ Редактировать`
- `⚙️ Настройки`
- `❓ Помощь`

## Примечания

- Токен не хранится в коде, только в `.env`.
- Для timezone используются названия IANA (`Europe/Moscow`, `Asia/Almaty` и т.д.).
- Детали ошибок пишутся в лог, пользователю отдается понятное сообщение.

