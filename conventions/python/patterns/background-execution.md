---
status: Draft
version: 0.1
last_updated: 2026-08-20
applies_to: web / service profiles
contract: CONVENTIONS-python.md (background execution — was §5 in 0.4)
---

# Background execution — three patterns, pick by need

> **Scope:** the three ways a Python service can do work outside the
> request path. Not a hierarchy — pick what fits the requirement. Each
> pattern is a starting point, not a full implementation.

---

## Decision table

| Pattern              | When                                                                  | Mechanism                                                            | Broker needed |
| -------------------- | --------------------------------------------------------------------- | -------------------------------------------------------------------- | ------------- |
| **Background task**  | Fire-and-forget after response, no durable semantics                  | FastAPI `BackgroundTasks` or controlled `asyncio.create_task` with shutdown handling | No            |
| **Worker**           | Long-running separate process, periodic or polling work              | Service-profile Python process with a loop                           | No            |
| **Job queue**        | Durable, retry, claim/visibility, multi-replica                       | DB-based queue (Postgres) or external broker                         | Only if external |

---

## Background task

- Use **only** for work that is genuinely fire-and-forget:
  - emit a metric, push a notification, write an audit row.
- If the process crashes mid-task, the work is lost. If the work
  has business value, escalate to **worker** or **job queue**.
- For `asyncio.create_task` outside a request context, hold a
  reference and attach a done-callback that logs exceptions —
  otherwise a raised exception is silently swallowed by the GC.
- FastAPI `BackgroundTasks` runs after the response is sent but
  shares the request lifecycle — a slow background task delays
  the response, not the response receipt.

## Worker

- A `service`-profile Python process running a loop. No HTTP.
- Owns one or more scheduled/poll responsibilities: cleanup,
  reconciliation, periodic sync, heartbeat, etc.
- Implementation skeleton lives in `src/<service>/main.py` as the
  entry point. Pattern stub: `docs/patterns/worker-template.md`
  (to be written when first worker is implemented).

## Job queue

- Required when:
  - the work must survive a process crash;
  - multiple replicas must not duplicate the work;
  - retries with backoff are needed;
  - visibility timeout / claim semantics matter.
- **If Postgres is already in the stack**, DB-based queue with
  `SELECT ... FOR UPDATE SKIP LOCKED` is the preferred low-overhead
  option for moderate throughput (<100 jobs/sec, single-digit replicas).
  Schema + worker loop: `docs/patterns/db-queue.md` (to be written
  when first queue is implemented).
- Higher throughput, multi-broker, or non-Postgres stack → ADR with
  `arq` (Redis), `taskiq`, or native SDK.

---

## Scheduled jobs

External scheduler preferred (k8s `CronJob`, системный cron). Worker
polling `run_at` is a fallback when no external scheduler is
available. Do not invent a custom scheduler inside a service — every
container orchestrator already provides one.

---

## Anti-patterns

- **Reaching for `asyncio.create_task` for work that must be durable.**
  Use the queue. The cost of a queue is upfront; the cost of
  "fire-and-forget that we later found was important" is an outage.
- **A worker that does HTTP I/O on every tick without a backoff.**
  Wakes 60×/min, hammers the remote, gets 429s. Always backoff
  on error and respect `Retry-After`.
- **Custom scheduler in app code.** External scheduler is a
  solved problem. `cron` is universal.
- **Mixing background task and queue in the same code path** for the
  same logical job. Pick one — the failure semantics differ, and
  debugging "did it run? when? how many times?" gets impossible.
