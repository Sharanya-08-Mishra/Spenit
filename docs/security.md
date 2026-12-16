# Security notes

## Implemented (Phase 1A)

- **Passwords:** bcrypt (12 rounds, random per-password salt). Plain passwords and hashes are never returned by the API or logged.
- **JWT:** HS256, signed with `SECRET_KEY` from the environment (`backend/.env`, git-ignored). The backend **refuses to start** if the secret is missing, a known placeholder, or shorter than 32 characters. Tokens expire after `ACCESS_TOKEN_EXPIRE_MINUTES` (default 60). Every request checks signature, expiry, required claims (`sub`, `iat`, `exp`), token type and that the user still exists. The accepted algorithm list is fixed server-side (so `alg: none` tokens are rejected).
- **Login errors:** wrong password and unknown email return the identical `401 Invalid email or password`, and a dummy hash is checked for unknown emails to reduce timing differences.
- **Duplicates:** emails are stored lowercased. Duplicate emails or student IDs return `409`. The database unique constraints are the real guard, so concurrent registrations are handled safely (`IntegrityError` becomes a `409`).

## Known limitations / future production improvements

1. **Token storage (`sessionStorage`).** The token is kept in `sessionStorage` so it disappears when the tab closes, but any cross-site scripting (XSS) bug could read it. Production options: httpOnly + Secure + SameSite cookies (with CSRF protection), or short-lived access tokens plus a rotating refresh token in an httpOnly cookie. Keep a strict Content-Security-Policy and avoid `dangerouslySetInnerHTML`.
2. **No rate limiting.** Login and registration can be brute-forced. Add per-IP and per-account throttling (e.g. `slowapi` or a reverse proxy), temporary lockouts, and CAPTCHA after repeated failures.
3. **No logout revocation.** Logout only clears the token in the browser. A stolen token stays valid until it expires. Production should add a token denylist or short expiries with refresh-token rotation.
4. **No email verification or password reset.**
5. **HTTPS** must be enforced in production, with `SECRET_KEY` held in a secrets manager.
6. **Secret rotation:** changing `SECRET_KEY` invalidates all sessions.
