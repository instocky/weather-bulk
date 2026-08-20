---
status: Draft
version: 0.1
last_updated: 2026-08-20
applies_to: web / service / cli profiles
contract: CONVENTIONS-python.md §2 (httpx baseline)
---

# httpx — timeouts per profile

> **Scope:** the right `Timeout(...)` defaults for each profile, and why
> the `cli` profile deliberately has none.

---

## Per-profile defaults

| Profile          | `Timeout(...)`                                       | Why |
| ---------------- | ---------------------------------------------------- | --- |
| `web` clients    | `Timeout(connect=5, read=10, write=10, pool=5)`      | bound a single request; pool wait should never dominate user latency |
| `service` clients | same as `web`                                       | service is a peer of `web`; no reason to be slower |
| `cli`            | **no timeout** — let the user Ctrl-C                 | CLI is interactive; an unintended hang should be cancelable, not timed out |

---

## Reference

```python
import httpx

# web / service
client = httpx.AsyncClient(
    timeout=httpx.Timeout(connect=5, read=10, write=10, pool=5),
)

# cli — explicit None
client = httpx.AsyncClient(timeout=None)  # user cancels with Ctrl-C
```

---

## Anti-patterns

- **No `Timeout` at all in `web`/`service`.** A single stuck remote
  call ties up a worker until the kernel TCP timeout (often 75s+).
- **Single `Timeout(30)` for everything.** A 30s connect timeout
  means a misconfigured DNS takes 30s to surface. Layer timeouts
  per phase: connect, read, write, pool.
- **`Timeout(0)` for "instant fail".** Use `Timeout(connect=0.001)`
  at minimum, or just let the underlying `OSError` surface — `0`
  has surprising semantics in some `httpx` versions.

---

## Long-running endpoints (LLM, transcription)

These need a **separate** timeout policy, not the default. Override
per call site:

```python
await client.post(
    url,
    json=payload,
    timeout=httpx.Timeout(connect=5, read=120, write=10, pool=5),
)
```

The read timeout grows (LLM token streaming takes 30-90s); everything
else stays tight. If a 120s read is the norm, the endpoint should be
behind a queue, not a synchronous HTTP call — see
`docs/patterns/db-queue.md`.
