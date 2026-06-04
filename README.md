# 🇩🇪 Deutsch Lernen Bot

Telegram-бот для вивчення німецької мови українською мовою.  
AI-викладач на базі GPT-4o-mini з персоналізованими уроками, тестами, словником та системою Spaced Repetition.

---

## Можливості

| Команда | Опис |
|---------|------|
| `/start` | Реєстрація та головне меню |
| `/lesson` | AI генерує урок під твій рівень (A1–C1) |
| `/vocabulary` | 20 нових слів з транскрипцією та прикладами |
| `/dialog` | Розмовна практика з носієм мови (AI) |
| `/test` | 10 питань multiple-choice з поясненням помилок |
| `/flashcards` | Повторення слів за алгоритмом Spaced Repetition (SM-2) |
| `/progress` | Статистика: слова, уроки, тести, серія днів |
| `/settings` | Зміна рівня, налаштування щоденних нагадувань |
| `/admin` | Адмін-панель (тільки для адміністраторів) |

---

## Tech Stack

- **Python** 3.12+
- **aiogram** 3.13 — асинхронний Telegram Bot framework
- **OpenAI** GPT-4o-mini — AI-викладач
- **PostgreSQL** 16 + **SQLAlchemy** 2.x async + **Alembic**
- **Redis** 7 — FSM storage, rate limiting
- **APScheduler** — щоденні нагадування
- **structlog** — структуроване логування
- **Docker** + **Docker Compose**
- **pytest** + **pytest-asyncio**

---

## Структура проекту

```
ai-bot/
├── app/
│   ├── bot/
│   │   ├── handlers/       # /start, /lesson, /vocabulary, /dialog,
│   │   │                   # /test, /flashcards, /progress, /admin, question
│   │   ├── keyboards/      # Inline & Reply клавіатури + CallbackData
│   │   ├── middlewares/    # DBSession → Auth → RateLimit → Analytics
│   │   ├── filters/        # AdminFilter
│   │   └── states.py       # FSM states (Registration, Dialog, Test, Flashcard)
│   │
│   ├── services/
│   │   ├── ai_service.py           # OpenAI інтеграція (retry, JSON parsing)
│   │   ├── lesson_service.py       # Генерація та збереження уроків
│   │   ├── vocabulary_service.py   # Словник + SM-2 алгоритм
│   │   ├── progress_service.py     # Агрегація статистики
│   │   └── notification_service.py # Щоденні сповіщення
│   │
│   ├── database/
│   │   ├── models/         # User, Lesson, VocabularyWord, Review,
│   │   │                   # TestResult, DailyStreak
│   │   ├── repositories/   # Typed async repositories (BaseRepository + 5 спеціалізованих)
│   │   └── migrations/     # Alembic (версія 0001: initial schema)
│   │
│   ├── core/
│   │   ├── config.py       # Pydantic Settings (auto-assembles DB/Redis URLs)
│   │   ├── logging.py      # structlog (JSON prod / colored dev)
│   │   └── prompts/        # Системні промпти для AI (teacher, dialog, test)
│   │
│   └── scheduler/
│       └── tasks.py        # APScheduler cron — щохвилинна перевірка notification_time
│
├── tests/
│   ├── conftest.py
│   ├── test_repositories/
│   ├── test_services/
│   └── test_handlers/
│
├── main.py
├── Dockerfile
├── docker-compose.yml
├── docker-compose.override.yml   # Dev overrides (ports, DEBUG, live-reload)
├── alembic.ini
├── pyproject.toml
└── .env.example
```

---

## Швидкий старт

### 1. Отримай необхідні токени

| Токен | Де отримати |
|-------|-------------|
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather) у Telegram → `/newbot` |
| `OPENAI_API_KEY` | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| `ADMIN_IDS` | Свій Telegram ID — [@userinfobot](https://t.me/userinfobot) |

---

### 2. Налаштування `.env`

```bash
cp .env.example .env
```

Відкрий `.env` та заповни:

```env
BOT_TOKEN=7123456789:AAExxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_MODEL=gpt-4o-mini
ADMIN_IDS=123456789

POSTGRES_PASSWORD=my_secure_password_123

REDIS_HOST=redis
REDIS_PORT=6379

TIMEZONE=Europe/Kyiv
```

> **Мінімум:** `BOT_TOKEN`, `OPENAI_API_KEY`, `POSTGRES_PASSWORD` — решта має значення за замовчуванням.

---

## Запуск через Docker (рекомендовано)

### Production

```bash
# Збудувати та запустити всі сервіси
docker compose up -d --build

# Перевірити логи бота
docker compose logs -f bot

# Зупинити
docker compose down
```

Порядок запуску автоматичний:
```
PostgreSQL (healthy) → Redis (healthy) → migrate (alembic upgrade head) → bot
```

### Development

```bash
# docker-compose.override.yml підхоплюється автоматично:
# - DEBUG=true, кольорові логи
# - PostgreSQL доступний на localhost:5432
# - Redis доступний на localhost:6379
# - Live-reload через volume mount

docker compose up --build
```

---

## Запуск локально (без Docker)

### Вимоги
- Python 3.12+
- PostgreSQL 16 (локально або через Docker)
- Redis 7 (локально або через Docker)

### Встановлення

```bash
# 1. Клонуй репозиторій
git clone <repo-url> && cd ai-bot

# 2. Створи віртуальне середовище
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate

# 3. Встанови залежності
pip install -e ".[dev]"
```

### Підняти тільки БД та Redis через Docker

```bash
docker compose up db redis -d
```

### Налаштувати `.env` для локального запуску

```env
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
REDIS_HOST=localhost
REDIS_PORT=6379
```

### Запустити бота

```bash
python main.py
```

---

## Міграції БД

```bash
# Застосувати всі міграції
alembic upgrade head

# Відкатити одну міграцію
alembic downgrade -1

# Перевірити поточну версію
alembic current

# Створити нову міграцію (автогенерація з моделей)
alembic revision --autogenerate -m "add_new_field"
```

> При запуску через Docker Compose міграції застосовуються автоматично сервісом `migrate`.

---

## Тести

```bash
# Запустити всі тести з coverage
pytest

# Тільки репозиторії
pytest tests/test_repositories/ -v

# Тільки сервіси
pytest tests/test_services/ -v

# Тільки хендлери
pytest tests/test_handlers/ -v

# З детальним coverage звітом
pytest --cov=app --cov-report=html
# Відкрий htmlcov/index.html у браузері
```

### Що покривають тести

| Модуль | Тести |
|--------|-------|
| `UserRepository` | `get_by_telegram_id`, `get_or_create`, `increment_ai_requests`, null-handling |
| `StreakRepository` | Перший день, consecutive, same-day no-op, gap reset, новий рекорд |
| `AIService` | OpenAI mock, JSON parse, invalid JSON → `ValueError`, dialog history |
| `VocabularyService` | **SM-2**: всі граничні випадки, `success_rate`, `generate_and_save` |
| `ProgressService` | `_progress_bar`, `format_progress_message`, паралельний `asyncio.gather` |
| Start handler | `/start` новий/існуючий, FSM state, рівень у відповіді |
| Lesson handler | Rate limit, AI error → graceful fallback, `mark_completed` idempotent |

---

## Rate Limiting

| Ліміт | Значення | Ключ Redis |
|-------|---------|-----------|
| Повідомлень на хвилину | 30 | `rate:msg:{user_id}` |
| AI-запитів на годину | 20 | `rate:ai:{user_id}` |

Налаштування в `.env`:
```env
RATE_LIMIT_MESSAGES_PER_MINUTE=30
RATE_LIMIT_AI_PER_HOUR=20
```

---

## Адмін-панель

Щоб стати адміністратором, додай свій Telegram ID у `.env`:

```env
ADMIN_IDS=123456789,987654321
```

Команда `/admin` показує:
- Загальна кількість користувачів
- Активних сьогодні
- Всього AI-запитів
- Уроків згенеровано

---

## Щоденні нагадування

Користувач обирає час у `/settings`. Scheduler перевіряє кожну хвилину чи є користувачі з таким `notification_time` та надсилає:
- 🌟 Слово дня з транскрипцією та прикладами
- 💬 Мотиваційне повідомлення
- Нагадування про невиконані flashcards

---

## Spaced Repetition (SM-2)

Реалізований класичний алгоритм SuperMemo 2:

| Оцінка | Значення | Дія |
|--------|---------|-----|
| 0 — ❌ Не знаю | Повний провал | Reset: interval=1, reps=0 |
| 3 — 😕 Важко | Правильно з трудом | Interval збільшується повільно |
| 5 — ✅ Легко | Ідеальна відповідь | Interval × ease_factor |

Новий `ease_factor = ef + 0.1 - (5 - q) × (0.08 + (5 - q) × 0.02)`, мінімум `1.3`.

---

## Змінні середовища

| Змінна | Обов'язкова | За замовчуванням | Опис |
|--------|------------|-----------------|------|
| `BOT_TOKEN` | ✅ | — | Telegram Bot API token |
| `OPENAI_API_KEY` | ✅ | — | OpenAI API key |
| `POSTGRES_PASSWORD` | ✅ | — | Пароль PostgreSQL |
| `ADMIN_IDS` | — | `[]` | Telegram ID адмінів (через кому) |
| `OPENAI_MODEL` | — | `gpt-4o-mini` | Модель OpenAI |
| `OPENAI_MAX_TOKENS` | — | `2048` | Ліміт токенів |
| `POSTGRES_HOST` | — | `db` | Хост PostgreSQL |
| `POSTGRES_DB` | — | `deutsch_bot` | Назва бази даних |
| `REDIS_HOST` | — | `redis` | Хост Redis |
| `DEBUG` | — | `false` | Режим дебагу |
| `LOG_LEVEL` | — | `INFO` | Рівень логування |
| `TIMEZONE` | — | `Europe/Kyiv` | Часовий пояс для scheduler |
| `RATE_LIMIT_AI_PER_HOUR` | — | `20` | Ліміт AI-запитів на годину |
| `RATE_LIMIT_MESSAGES_PER_MINUTE` | — | `30` | Ліміт повідомлень на хвилину |

---

## Корисні команди Docker

```bash
# Переглянути логи в реальному часі
docker compose logs -f bot

# Перезапустити тільки бота (без rebuild)
docker compose restart bot

# Увійти в контейнер бота
docker compose exec bot bash

# Запустити міграції вручну
docker compose run --rm migrate alembic upgrade head

# Очистити всі дані (НЕБЕЗПЕЧНО!)
docker compose down -v
```

---

## Ліцензія

MIT License — використовуй вільно.
