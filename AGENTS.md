# AGENTS.md

Guidance for AI coding agents (and humans) working in this repository.

## What this repo is

A **standards-only** repository. No application code lives here.
Contents are normative documents consumed by other Python projects.

- Baseline: [`conventions/python/CONVENTIONS.md`](conventions/python/CONVENTIONS.md) — mandatory
- Patterns: [`conventions/python/patterns/`](conventions/python/patterns/) — opt-in

Do not add runtime code, tests, or `pyproject.toml` here.

## Reading order

1. [`conventions/python/CONVENTIONS.md`](conventions/python/CONVENTIONS.md) — global rules every Python
   project in scope must follow.
2. [`conventions/python/patterns/<slug>.md`](conventions/python/patterns/) — only the patterns the
   consuming project has explicitly opted into.

If a pattern contradicts [`CONVENTIONS.md`](conventions/python/CONVENTIONS.md),
[`CONVENTIONS.md`](conventions/python/CONVENTIONS.md) wins.
Patterns may tighten rules, never relax them.

## Adding a new pattern

Use the template below. Filename: `conventions/python/patterns/<slug>.md`
where `slug` is kebab-case and matches the pattern's primary topic.

```markdown
# <Pattern Title>

## Status

Draft | Accepted | Deprecated

## Context

When does this pattern apply? Profile(s): web | service | cli | lib.

## Decision

What to do. Concrete code or config snippets preferred.

## Consequences

Trade-offs, what becomes harder, what becomes easier.

## Cross-references

- CONVENTIONS.md §<N>
- related pattern: <other-slug>
```

Rules:

- One topic per file. Do not combine unrelated patterns.
- Keep code snippets runnable in isolation. Pin library versions when relevant.
- Status `Accepted` only after TL review. `Draft` is the default for new files.
- Cross-link from [`CONVENTIONS.md`](conventions/python/CONVENTIONS.md) only if the rule is
  universal across all four profiles.

## Editing existing patterns

- Do **not** silently change rules. Bump `Status` to `Deprecated` and
  create a replacement file.
- Style and typo fixes are fine in place; keep diffs small.
- When deprecating, leave a one-line forward pointer in the old file:
  `> Deprecated — see <new-slug>.md`

## What agents must NOT do

- Do not add `requirements.txt`, `pyproject.toml`, `setup.cfg`, or any
  build/lint config — there is nothing to build.
- Do not move files across the `conventions/python/` boundary without
  TL approval.
- Do not commit secrets, real tokens, or real customer data to example
  snippets. Use obvious placeholders (`<API_KEY>`, `example.com`).

## Exception — `app/` (web-bulk reference implementation)

This repo also hosts a **reference implementation** of a Python web
service that consumes these conventions, in the following directories:

- `app/` — FastAPI application (the `web` profile, opt-in `web` and `db` groups)
- `tests/` — pytest + pytest-asyncio (strict) + respx
- `docs/ARCHITECTURE.md` — design notes for the reference app
- `pyproject.toml` — at the repo root, **only because the reference app
  lives here**. Keep deps aligned with `conventions/python/CONVENTIONS.md`
  §2-3; do not introduce libraries that the conventions forbid in §5.
- `Dockerfile`, `.env.example`, `.pre-commit-config.yaml`, `README.md` —
  tooling for the reference app.

These files are an **example of how to apply the conventions**, not part
of the standards themselves. Changes here must not silently modify
`conventions/`. If a change in `app/` reveals a missing rule, fix it in
`conventions/` first, then port the fix back to `app/`.

## File-level frontmatter (optional but recommended)

For accepted patterns:

```yaml
---
status: accepted
last_updated: 2026-08-20
---
```

For [`CONVENTIONS.md`](conventions/python/CONVENTIONS.md) the frontmatter is mandatory and must
include `version` and `last_updated`.
