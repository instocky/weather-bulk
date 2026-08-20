# web-bulk — Architecture Notes

> Design decisions behind this FastAPI app. Companion to
> `conventions/python/CONVENTIONS.md` and the patterns under
> `conventions/python/patterns/`.

## Stack rationale

- **FastAPI + Jinja2 (server-rendered).** Per the `web` profile in
  `CONVENTIONS.md` §2.1. No SPA — the app is small enough that a JSON
  API would be ceremony without benefit.
- **SQLite (aiosqlite).** Read-mostly reference data, one table, single
  process. Switch to Postgres via `WEB_BULK_DATABASE_URL` when needed;
  the ORM code does not change.
- **httpx async + tenacity retry.** Per `httpx-timeouts.md` and
  `retry-budget.md`. No `requests`, no `urllib3` — httpx covers all needs.
- **pydantic v2 + pydantic-settings.** Validation and config in one tool.
  No `os.getenv` scattered around — single `Settings` class.

## Module map

```
app/
├── main.py             # FastAPI app, lifespan (engine + client + templates)
├── config.py           # Settings (env-driven, prefix WEB_BULK_)
├── db.py               # AsyncEngine, session factory, init_db
├── api/v1/             # HTTP routes
│   ├── health.py       # GET /health
│   └── weather.py      # GET /, GET /weather/{slug}
├── services/
│   ├── city_repository.py  # read-only queries on `cities`
│   ├── weather_service.py  # glue: city lookup + Open-Meteo fetch
│   ├── weather_codes.py    # WMO code → RU label
│   └── errors.py           # CityNotFoundError, UpstreamUnavailableError
├── clients/
│   └── open_meteo.py   # async httpx client + tenacity retry
├── models/             # pydantic DTOs + SQLAlchemy ORM
├── data/cities_seed.py # reference list, seeded on first startup
├── templates/          # Jinja2
└── static/             # CSS
```

## Key design choices

### City storage: SQLite, not config file

The spec v1 had a hardcoded list; the user upgraded to SQLite for
extensibility. Trade-off: more code (ORM, repo, migrations concept) but
adding a city is a one-line edit to `cities_seed.py` + DB row insert,
no redeploy needed. We deliberately skip `alembic` — one table, no
schema churn.

### `init_db()` is idempotent

`init_db()` runs on every startup. It calls `create_all()` (no-op if
tables exist) and seeds only when the `cities` table is empty. This
makes the deployment story trivial: first start = seed, subsequent
starts = no-op. Manual user edits to the DB are preserved.

### Retry budget, not retry count

`OpenMeteoClient` uses `stop_after_attempt(3) | stop_after_delay(30)`.
Whichever fires first. Per `retry-budget.md` — wall-clock budget beats
"3 free attempts at any cost". 4xx (except 429) does NOT retry — it's
a client error, retrying won't help.

### Error mapping at the API boundary

Domain errors (`CityNotFoundError`, `UpstreamUnavailableError`) live in
`services/errors.py` and propagate up. The route layer in
`api/v1/weather.py` maps them:
- `CityNotFoundError` → `HTTPException(404, ...)`
- `UpstreamUnavailableError` → render `error.html` with status 502

The service layer never knows about HTTP status codes. This keeps
service logic reusable from non-HTTP entry points (CLI, background
worker, etc.).

### Server-rendered HTML, minimal JS

We render HTML in Jinja2 and serve a single CSS file. No JS framework,
no build step, no Node. The trade-off is interactivity limits (no live
search, no client-side refresh) — for a 5-city reference app, that's
fine. When requirements grow, swap one template for a small SPA.

## What's NOT here (deliberate)

- **No auth.** Read-only public weather — no users, no sessions.
- **No write APIs.** Cities are seeded; user cannot add through the UI.
- **No background refresh.** Every request hits Open-Meteo. With 5
  cities and Open-Meteo's 10k/day free limit, this is fine. A real
  deployment would cache for 10 minutes (per the location's natural
  refresh cadence).
- **No 429 retry-after handling.** Open-Meteo's free tier won't hit
  rate limits at this scale. If/when it does, follow
  `retry-budget.md` §"Special case: HTTP 429".
- **No alembic.** One table. `create_all` is enough.
- **No docker-compose / k8s / CI.** This is a reference app; deployment
  is out of scope.

## Testing strategy

- **Unit (36 tests):** pure logic, no I/O. `services/`, `models/`, parsing.
- **Integration (8 tests):** FastAPI `TestClient` with in-memory SQLite
  + `AsyncMock` for `OpenMeteoClient`. The production lifespan is
  replaced with a no-op; `app.state` is wired by hand.
- **No real Open-Meteo calls in tests.** `respx` mocks httpx in the
  client unit tests. Integration tests mock the entire client.
- **Coverage target: 60%+ overall** (per `testing-httpx.md` CI gate).
  Branch coverage, not line coverage.

## Open questions / future work

- **Caching.** Pluggable seam is in `WeatherService` — a 5-minute TTL
  cache there avoids hammering Open-Meteo.
- **Multi-city dashboard.** Already trivial — `home.html` could
  include current temp for each city by calling `service` in a loop.
- **Geocoding.** Spec v1 skipped it. Easy to add — `OpenMeteoClient`
  can host a `geocode(name)` method backed by
  `geocoding-api.open-meteo.com/v1/search`.
- **Localization.** All UI is hardcoded Russian. Add i18n via
  `Babel` + `gettext` if needed.
