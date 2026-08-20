---
status: Draft
version: 0.1
last_updated: 2026-08-20
applies_to: web / service / cli profiles (lib may use plain pydantic only)
contract: CONVENTIONS-python.md §2
---

# Config — pydantic-settings

> **Scope:** one `Settings` class, one place. `os.getenv(...)` is allowed
> only inside `config.py`. This file is the contract for the `.env` shape,
> prefix conventions, and known parsing gotchas.

---

## Reference implementation

```python
# src/<service>/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="<SERVICE>_",     # e.g. DOCENGINE_
        case_sensitive=False,
        extra="ignore",
    )

    api_key: str                  # required — fails fast at startup
    timeout_sec: float = 30.0
    log_level: str = "INFO"

settings = Settings()  # module-level singleton
```

---

## Rules

1. **One `Settings` class, one `settings` instance.** Module-level singleton
   in `config.py`. No new instances elsewhere.
2. **`os.getenv(...)` allowed only inside `config.py`.** Anywhere else,
   import `settings` from `config.py`.
3. **`.env` is in `.gitignore`.** Never checked in.
4. **`.env.example` is checked in** with empty values — documents all
   required vars and their format.
5. **Required fields fail fast at startup.** No `Optional[str] = None`
   for keys the service cannot run without.
6. **`env_prefix` is per service.** `<SERVICE>_<KEY>` in `.env`,
   `<key>` in code. Prevents collisions in shared environments.
7. **`extra="ignore"`** — service must not crash on unknown env vars
   (forward compatibility for new vars in shared env).

---

## Known gotchas

- **`.env` format: `KEY=value` only.** No type annotations.
  `FOO: str = "bar"` is **not** valid `python-dotenv` syntax and
  `pydantic-settings` will silently fall back to in-code defaults,
  masking misconfiguration. Symptom in logs:
  `python-dotenv could not parse statement`.
- **Prefix case sensitivity.** `case_sensitive=False` makes the
  `env_prefix` itself case-insensitive — keep prefix uppercase
  (`DOCENGINE_`) for consistency.
- **`.env` vs real env vars.** Real env vars override `.env` values
  (later source wins). For prod-style deployment this is correct;
  in dev, do not mix — pick one source of truth.
- **List / dict values.** Use JSON strings in `.env`
  (`FOO='["a","b"]'`), not comma-separated — `pydantic-settings`
  parses JSON natively.
