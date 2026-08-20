---
status: Draft
version: 0.1
last_updated: 2026-08-20
applies_to: any profile that calls external HTTP / RPC
contract: CONVENTIONS-python.md §2 (tenacity baseline)
---

# Retry — tenacity with a hard budget

> **Scope:** when to retry, when not to, and the `tenacity` defaults that
> prevent the classic "3 free attempts × 10s wait = 30s before we even
> start to fail" mistake.

---

## Decision table

| Failure                                     | Retry? | Why                                  |
| ------------------------------------------- | :----: | ------------------------------------ |
| `httpx.TimeoutException`                    |  yes   | network blip, safe on idempotent     |
| `httpx.ConnectError`, `RemoteProtocolError` |  yes   | same                                 |
| HTTP 5xx (500, 502, 503, 504)               |  yes   | server-side transient                |
| HTTP 429 (rate limit)                       |  yes   | honor `Retry-After`                  |
| HTTP 4xx other than 429                     |  no    | client error — fix the request       |
| Non-idempotent POST without idempotency key |  no    | will duplicate the side effect       |
| DB transaction conflict (per driver)        | custom | see driver docs                      |

**When in doubt, don't decorate. Let the error propagate.**

---

## Default `tenacity` decorator

For idempotent calls only:

```python
from tenacity import (
    RetryError, Retrying, retry_if_exception,
    stop_after_attempt, stop_after_delay, wait_exponential,
)

def _is_retryable(exc: BaseException) -> bool:
    # implementation: map to decision table above
    ...

def retry_default() -> Retrying:
    return Retrying(
        stop=stop_after_attempt(3) | stop_after_delay(30),  # budget, not attempts
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception(_is_retryable),
        reraise=True,
    )
```

Key points:

- **`stop_after_attempt(3) | stop_after_delay(30)`** — whichever fires
  first. Total wall-clock budget 30s, not "3 free attempts at any cost".
- **`wait_exponential(multiplier=1, min=1, max=10)`** — 1s, 2s, 4s, 8s...
  capped at 10s so we don't sleep forever in a tight retry loop.
- **`reraise=True`** — the original exception propagates after the budget
  is exhausted. `RetryError` is not what the caller wants to see.

---

## Special case: HTTP 429

Blanket exponential backoff is wrong for 429. The server tells you when
to come back via `Retry-After`:

```python
# Build a per-call Retrying that reads Retry-After dynamically
def retry_with_rate_limit() -> Retrying:
    return Retrying(
        stop=stop_after_delay(30),
        wait=lambda retry_state: _wait_retry_after(retry_state),  # custom
        retry=retry_if_exception(_is_retryable_429_or_5xx),
        reraise=True,
    )
```

The custom wait function parses `Retry-After` from the last exception
metadata and returns the appropriate `float` seconds.

---

## Anti-patterns

- **`@retry()` with no `stop=`** — infinite retries, the worst kind of
  outage.
- **Retrying non-idempotent POSTs without an idempotency key** — will
  create duplicate side effects.
- **Same `tenacity` config for every endpoint** — slow LLM calls, fast
  cache reads, and rate-limited APIs want different budgets. Use named
  factories (`retry_default`, `retry_with_rate_limit`, `retry_llm`)
  and pick per call site.
