---
status: Draft
version: 0.1
last_updated: 2026-08-20
applies_to: all profiles (stdlib default; structlog opt-in via `obs` group)
contract: CONVENTIONS-python.md §2 (obs opt-in group)
---

# Logging — stdlib default, structlog opt-in

> **Scope:** the logging contract every service in the workspace follows.
> Stdlib by default for zero-config dev; opt into `structlog` with JSON
> renderer for production.

---

## Defaults

| Environment | Library                                       | Why                            |
| ----------- | --------------------------------------------- | ------------------------------ |
| dev         | stdlib `logging` — zero config                | works out of the box           |
| production  | opt-in `obs` group → `structlog` + JSON renderer | machine-parseable, ship to log aggregator |

---

## Rules

1. **Every log line carries a correlation id** —
   `request_id` for `web`, `session_id` for `service`.
   Set via contextvar middleware at the entry point; read at log emission.
2. **No `print(...)` in production code.** Use
   `log = structlog.get_logger()` or `logging.getLogger(__name__)`.
   `print` survives linters, ignores level, and cannot be JSON-rendered.
3. **Module-level logger, not function-level.** Capture `__name__` once:
   ```python
   log = structlog.get_logger(__name__)
   ```
4. **No secrets in logs.** Applications must not log tokens, API keys,
   passwords, PII, or full request bodies without redaction. Sensitive
   fields are project-defined and explicitly redacted.
5. **Log levels carry meaning.**
   - `DEBUG` — only with `--verbose` / `LOG_LEVEL=DEBUG`.
   - `INFO` — service lifecycle (start, stop, config summary).
   - `WARNING` — recoverable anomaly (retry, degraded dependency).
   - `ERROR` — operation failed, needs attention.
   - `CRITICAL` — service cannot continue.

---

## structlog wiring (opt-in)

```python
# src/<service>/obs.py
import logging
import structlog

def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        format="%(message)s",
        level=getattr(logging, level.upper()),
    )
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, level.upper())
        ),
    )
```

Call `configure_logging(settings.log_level)` at startup. Add
`structlog.contextvars.bind_contextvars(request_id=...)` in middleware.

---

## Anti-patterns

- **Mixing `print` and `logging`** in the same module — readers can't
  tell what level they get.
- **String-formatting the log message** — `log.info(f"user {id} did X")`
  forces string allocation even if the level is filtered. Use
  `log.info("user did X", user_id=id)` so the structured fields are
  preserved through the JSON renderer.
- **Logging exceptions with `log.info("failed", e)`** — use
  `log.exception("failed")` / `log.error("failed", exc_info=True)` so
  the traceback is captured.
