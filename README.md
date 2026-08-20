# weather-bulk

Погодное веб-приложение: текущая погода + прогноз 5 дней по списку городов.
Данные — [Open-Meteo](https://open-meteo.com/) (бесплатно, без ключа).

> **Это reference-реализация** `web` profile из
> `conventions/python/CONVENTIONS.md`. Живёт в этом репо как
> исключение (см. `AGENTS.md` → "Exception — app/").

## Возможности

- `/` — список городов (хардкод, в SQLite через `app/data/cities_seed.py`)
- `/weather/{slug}` — текущая погода, почасовой прогноз 24ч, прогноз на 5 дней
- `/health` — liveness
- Метрические единицы (°C, км/ч)
- UI на русском
- Retry с budget 30с на сетевые сбои (per `retry-budget.md`)
- Graceful 502 при недоступности Open-Meteo

## Стек

- **Python 3.12+**
- **FastAPI** + Jinja2 (server-rendered HTML)
- **httpx** async + **tenacity** retry
- **SQLite** (aiosqlite) — справочник городов
- **pydantic-settings** — конфигурация
- **pytest** + **respx** — тесты (44 шт.)

## Установка

Требуется [uv](https://github.com/astral-sh/uv).

```bash
uv sync
```

## Запуск

```bash
uv run uvicorn app.main:app --reload
```

Открыть <http://127.0.0.1:8000/>.

На первом запуске `init_db()` создаст `web_bulk.db` и засеет 5 городов.

## Тесты

```bash
uv run pytest            # все 44 теста
uv run pytest -m ""      # все
uv run pytest tests/unit # только unit
```

## Конфигурация

Все настройки через env-переменные с префиксом `WEB_BULK_` (см. `.env.example`).
Основные:

| Var                            | Default                             | Description                          |
| ------------------------------ | ----------------------------------- | ------------------------------------ |
| `WEB_BULK_DATABASE_URL`        | `sqlite+aiosqlite:///./web_bulk.db` | DB DSN                               |
| `WEB_BULK_REQUEST_TIMEOUT_SEC` | `10.0`                              | httpx read timeout                   |
| `WEB_BULK_MAX_RETRIES`         | `3`                                 | tenacity attempts (budget 30s total) |
| `WEB_BULK_DEBUG`               | `false`                             | SQL echo + debug logging             |

## Добавление города

Отредактируй `app/data/cities_seed.py` — добавь запись в `CITIES_SEED`.
Перезапусти приложение: `init_db()` подхватит новый город, если таблица пуста.
Если таблица уже не пуста — добавь запись напрямую в SQLite или сбрось БД:

```bash
rm web_bulk.db && uv run uvicorn app.main:app --reload
```

## Структура

```
app/
├── main.py             # FastAPI app + lifespan
├── config.py           # Settings (pydantic-settings)
├── db.py               # SQLAlchemy async engine + init_db
├── api/v1/             # HTTP routes
├── services/           # Business logic (city repo, weather svc, codes)
├── clients/            # External API wrappers (open_meteo)
├── models/             # pydantic DTOs + SQLAlchemy ORM
├── data/               # Seed data
├── templates/          # Jinja2 templates
└── static/             # CSS
tests/
├── unit/               # 36 unit tests
└── integration/        # 8 integration tests
docs/
└── ARCHITECTURE.md     # Design notes
```

См. `docs/ARCHITECTURE.md` для деталей по решениям.

## Лицензия данных

Open-Meteo: CC BY 4.0 — атрибуция в footer шаблона.
