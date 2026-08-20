---
status: Draft
version: 0.1
last_updated: 2026-08-20
applies_to: web / service profiles
contract: CONVENTIONS-python.md §2 (httpx + tenacity baseline)
---

# Error handling

> **Scope:** translate domain exceptions to RFC 7807 Problem Details at the
> HTTP boundary, never let raw `Exception` reach the client, never let
> domain exceptions leak across module boundaries without a stable code.

---

## Contract

1. **Custom exception types per module/area.** Each carries
   `status_code` (int) and `code` (stable string, kebab-case, project-scoped).
2. **One global exception handler** translating domain exceptions to
   RFC 7807 Problem Details (`type`, `title`, `status`, `detail`, `instance`).
3. **Raw `Exception` never reaches the client.** Unhandled exceptions map
   to 500 with `code: "internal-error"` and no detail leakage.
4. **Domain exceptions are value objects** — they may carry data, but the
   `code` is the only stable identifier clients should switch on.
5. **Logging happens at the handler boundary**, not at raise sites. Raise
   sites do not log; they propagate. The handler logs once with full
   context (request_id, user_id, exception chain).

---

## When to extend

- Need a 4xx with a domain-specific body (e.g. "payment requires step-up
  auth") → add a domain exception with its own `status_code` + `code`.
- Need to distinguish two "validation failed" cases client-side →
  different `code`, same `status_code=400`.
- Need to translate third-party exceptions (e.g. SQLAlchemy errors) into
  domain ones → do it in a thin adapter at the boundary, not in services.
