---
status: Draft
version: 0.1
last_updated: 2026-08-20
applies_to: web profile only
contract: CONVENTIONS-python.md §2 (web)
---

# Health checks — `/health` vs `/ready`

> **Scope:** two endpoints with two different jobs. `/health` answers
> "is the process alive"; `/ready` answers "is the process able to serve
> traffic". Conflating them is a top-3 cause of unsafe rolling deploys.

---

## Endpoints

| Endpoint   | Returns                                                                  |
| ---------- | ------------------------------------------------------------------------ |
| `/health`  | 200 always (liveness — process is up, event loop running)                |
| `/ready`   | 200 only when the service can accept requests; 503 otherwise             |

---

## `/health` — liveness

- Always returns 200 if the process is up and the event loop is responsive.
- Does **not** check any external dependency.
- Used by the orchestrator (k8s `livenessProbe`) to decide whether to
  restart the process.

**Implementation contract:** cheap (no I/O), bounded response time
(<100ms), no side effects.

---

## `/ready` — readiness

- Returns 200 only when the service can accept requests.
- Performs a **real** check of dependencies the service **needs to start
  accepting requests at all** — typically:
  - primary database (a `SELECT 1` or equivalent);
  - required cache (a `PING`);
  - required auth provider (a key/secret sanity check).
- A **degraded optional dependency** (LLM provider, search engine,
  optional microservice) does **not** make the service not-ready.

**Implementation contract:** `return {"ok": True}` is forbidden — it
defeats the entire point. Document which dependencies are
startup-critical in `ARCHITECTURE.md`. The check itself may be cached
for 1-5s to avoid hammering a flapping dependency on every probe.

---

## Anti-patterns

- **`/ready` returning `{"ok": True}`.** Rolling deploys become unsafe
  because the orchestrator routes traffic to instances that have not
  yet connected to the database.
- **`/health` checking the database.** A 30s database hiccup makes k8s
  restart every replica simultaneously. Liveness and readiness are
  independent signals.
- **Single endpoint with combined semantics.** Different probes want
  different signals. Two endpoints is the contract.
- **Caching `/ready` longer than the probe interval** — the cached
  result lies. Cache for at most 1-2 probe intervals.

---

## Reference

```python
# src/<service>/api/v1/health.py
from fastapi import APIRouter, Response, status

router = APIRouter()

@router.get("/health")
async def health() -> dict:
    return {"status": "ok"}

@router.get("/ready")
async def ready(response: Response) -> dict:
    checks = {
        "db": await _db_ping(),
        # "cache": await _cache_ping(),  # if startup-critical
    }
    ok = all(c["ok"] for c in checks.values())
    if not ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {"status": "ready" if ok else "not-ready", "checks": checks}
```
