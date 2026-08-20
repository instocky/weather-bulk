---
status: Draft
version: 0.1
last_updated: 2026-08-20
applies_to: web profile (opt-in `auth` group)
contract: CONVENTIONS-python.md §2.1 (auth)
---

# Auth — JWT + Argon2

> **Scope:** application-owned authentication. Not a framework, not a library
> that owns the user schema. Argon2id for password hashing, signed JWT for
> access tokens. Everything here is **contract** — the rules you must satisfy.

---

## Stack

- **Password hashing:** `argon2-cffi>=23` (Argon2id default).
- **Access tokens:** `pyjwt[crypto]>=2.8` — RS256/ES256 for multi-service,
  HS256 for single-service.
- **OAuth2/OIDC client flows (opt-in):** `authlib>=1.3`.
- **SAML / enterprise SSO:** requires an ADR — not in baseline.

---

## Required security rules

1. **Algorithm allowlist on decode.** Never trust `alg` from the client.
   Allowlist exactly one algorithm per deployment.
2. **Claims.** `exp` required, `sub` required, `iat` preferred. Reject any
   token missing `exp` — there is no "no expiry" mode.
3. **Signing key from `Settings` only.** Never from env literal, never
   hard-coded, never in a config file. Rotate via deploy, not by editing
   `.env`.
4. **Password hash never appears in DTOs or API responses.** Pydantic models
   representing `User` must not include the hash field; serialize through a
   dedicated response schema.
5. **Argon2 verification is timing-safe by default** (`argon2-cffi`'s
   `PasswordHasher().verify`). Do not re-implement comparison.
6. **Refresh token rotation** is a per-project decision. Document the choice
   in `ARCHITECTURE.md` and link to the rotation pattern used.
7. **OAuth2/OIDC client flows** → `authlib` (opt-in `oauth` group).
8. **SAML / enterprise SSO** → ADR.

---

## When to extend

| Need                           | Action                                  |
| ------------------------------ | --------------------------------------- |
| Multi-service / federated auth | RS256 with public-key fetch (JWKS)      |
| Add refresh tokens             | Document rotation policy per project    |
| OAuth2 login (Google, etc.)    | Add `oauth` opt-in; use `authlib`       |
| SAML / enterprise IdP          | Open an ADR — out of contract scope     |
