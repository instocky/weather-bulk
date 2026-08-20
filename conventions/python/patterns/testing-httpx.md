---
status: Draft
version: 0.1
last_updated: 2026-08-20
applies_to: all profiles
contract: CONVENTIONS-python.md §3 (dev stack)
---

# Testing — pytest + respx + branch coverage

> **Scope:** the test contract — directory layout, `pytest` config,
> httpx mocking, and the coverage gate. Per-path coverage targets are
> project convention, not tool-enforced.

---

## Layout

```
tests/
├── conftest.py
├── unit/                # no I/O, no network
└── integration/         # httpx mocks via respx, DB fixtures
```

- **Unit:** pure logic, no I/O. Should run in milliseconds.
- **Integration:** exercises the wiring — HTTP mocks via `respx`, real
  DB via test fixtures, real queue / cache if applicable. Network calls
  to external services go through `vcrpy` cassettes.

---

## `pytest` config

```toml
# pyproject.toml
[tool.pytest.ini_options]
asyncio_mode = "strict"     # explicit @pytest.mark.asyncio everywhere
testpaths = ["tests"]
addopts = "-ra -q --strict-markers"
```

`asyncio_mode = "strict"` is the contract — every async test gets the
`@pytest.mark.asyncio` marker explicitly. This prevents the "I forgot
to mark it and it ran sync and passed" silent bug.

---

## httpx mocking — `respx`

`respx` is the standard mock for `httpx`. `vcrpy` for record/replay
scenarios (real provider, recorded once, replayed forever).

```python
import respx
from httpx import Response

@respx.mock
async def test_user_fetch():
    respx.get("https://api.example.com/users/1").mock(
        return_value=Response(200, json={"id": 1, "name": "Alice"})
    )
    result = await user_service.fetch(1)
    assert result.name == "Alice"
```

`respx` integrates with `httpx.AsyncClient` used as a transport — no
monkey-patching of business code, no fake client class to maintain.

---

## Coverage gate

```toml
# pyproject.toml
[tool.coverage.run]
branch = true
source = ["src/<service>"]

[tool.coverage.report]
fail_under = 60        # overall CI gate
show_missing = true
exclude_lines = [
    "pragma: no cover",
    "raise NotImplementedError",
    "if TYPE_CHECKING:",
    "if __name__ == .__main__.:",
]
```

**Branch coverage, not line coverage.** A line covered only on the
true branch hides an entire class of "did we handle `None`?" bugs.

**Single gate, project-wide.** Per-path targets like
`services/ >= 80%` are project convention checked in code review, not
a second tool-enforced threshold. Two enforcement points = drift.

---

## CI pipeline

```bash
pytest --cov                                    # tests + coverage
ruff check                                      # lint
ruff format --check                             # format
mypy src/                                       # type check
pip-audit                                       # CVE scan
uv pip check                                    # dep consistency
```

Each step fails the pipeline independently. Do not collapse into a
single script — the failure surface stays legible.

---

## Anti-patterns

- **Mocking the function under test.** Test through the public API;
  the mock is for the dependency, not the system.
- **`asyncio_mode = "auto"`.** Hides missing markers, makes async/sync
  boundaries invisible. Always `strict`.
- **Coverage as a target, not a signal.** `fail_under = 60` is a floor,
  not a goal. If 100% is easy, the test isn't testing the hard parts.
- **Per-test fixtures recreating the world.** Heavy fixtures belong in
  `conftest.py` with appropriate scope (`session` for DB, `function`
  for transaction state).
