# Collaboration Guide

## Responsibilities

| Area | Owner | Scope |
|---|---|---|
| Backend and data | Member A | `backend/` (models, routes, schemas, services, auth, tests), DB changes, `docs/database-schema.md` |
| Frontend | Member B | `frontend/` (pages, components, layouts, hooks, context, services), UI/UX, charts |
| ML and insights | Member C | `ml/` (data, preprocessing, training, evaluation, prediction), implements the ML contract in `docs/api-contract.md` |

Shared files need agreement from the owners before a change: `docs/*`, `.env.example`, `README.md`, `backend/requirements.txt`, `frontend/package.json`. Contract changes go in their own small PR so that everyone sees them.
The backend owner wires the `/predict/*` routes to `ml/prediction/`; the ML owner provides the functions.

## Branches

- `main`: always runnable, never pushed to directly.
- Names: `feature/<area>-<short-name>`, `fix/<area>-<short-name>`, `docs/<short-name>`, with `<area>` one of `backend`, `frontend`, `ml`. Examples: `feature/backend-expenses-crud`, `fix/frontend-login-redirect`.
- Keep branches short-lived (at most 1–2 days). Rebase or merge `main` into your branch before opening a PR.

## Commits

Imperative, concise subject lines, with an optional prefix: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`.

## Pull requests

1. Open the PR against `main`, with a title that follows the commit style.
2. The description covers what changed, how it was tested, and linked contract/schema changes.
3. Keep PRs small, focused and under about 400 lines where possible.
4. At least one teammate reviews it. Review within a few hours.
5. Before requesting review: backend starts, `npm run lint` and `npm run build` pass, and new logic has tests.
6. Squash merge, then delete the branch.
7. Never commit `.env`, databases, model artifacts or secrets.
