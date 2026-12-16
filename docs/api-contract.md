# API Contract (v1)

Base URL: `/api/v1` (dev: Vite proxies `/api` to `http://127.0.0.1:8000`). JSON only. Interactive docs at `/docs`.
Only `GET /health` is implemented in Phase 0; everything else is the agreed contract.

## Conventions

- **Auth:** `Authorization: Bearer <token>` on everything except `/health`, `/auth/register`, `/auth/login`.
- **IDs:** integers. **Money:** INR rupees with at most 2 decimal places (JSON number). Paise is a database-internal storage detail and is never exposed by the API. The server parses amounts as `Decimal` (never `float`) and rejects more than 2 decimal places. **Dates:** `YYYY-MM-DD`. **Timestamps:** ISO-8601 UTC.
- **Lists:** `?limit=50&offset=0`, returned as `{ "items": [...], "total": N }`.
- **Errors:** `{ "detail": "message" }` for 400/401/403/404/409; `422` returns FastAPI's validation list in `detail`.
- Fields ending with `?` are optional.

## System

| Method | Path | Response |
|---|---|---|
| GET | `/health` | `200 {"status":"ok","app":"Spenit API","version":"0.1.0"}` |

## Auth and users

| Method | Path | Request | Response |
|---|---|---|---|
| POST | `/auth/register` | `{email, full_name, password, student_id?}` | `201 User` |
| POST | `/auth/login` | `{email, password}` | `200 {access_token, token_type:"bearer", expires_in}` (`expires_in` in seconds) |
| GET | `/users/me` | | `User` |

`User = {id, email, full_name, student_id, created_at}` (never includes any password data)

**Implemented in Phase 1A.** Rules and errors:
- Email is trimmed, lowercased and must be valid. `full_name` is 2-120 chars. `student_id` is optional (max 32; blank = none).
- Password: 8-72 bytes with at least one letter and one digit.
- Errors: `409` duplicate email or student ID, `422` validation, `401 {"detail":"Invalid email or password"}` for any login failure (same message for unknown email and wrong password), `401` with `WWW-Authenticate: Bearer` for a missing, invalid, expired or wrong-type token.
- Tokens are JWT (HS256) with `sub` (user id), `iat`, `exp` and `type: access`. See [security.md](security.md).

## Categories and vendors

| Method | Path | Notes |
|---|---|---|
| GET | `/categories` | System defaults plus the user's own |
| POST | `/categories` | `{name, icon?}` Ã¢â€ â€™ `201 Category` |
| GET | `/vendors` | Campus vendors (`?type=cafeteria`) |

`Category = {id, name, icon, is_system}`, `Vendor = {id, name, vendor_type, location, is_active}`

## Expenses

| Method | Path | Notes |
|---|---|---|
| GET | `/expenses` | Filters: `from`, `to`, `category_id`, `vendor_id`, `group_id`, `trip_id` |
| POST | `/expenses` | Body below Ã¢â€ â€™ `201 Expense` |
| GET / PUT / DELETE | `/expenses/{id}` | |

Request: `{amount, spent_on, description?, category_id?, vendor_id?, group_id?, trip_id?}`
`Expense = {id, user_id, amount, spent_on, description, category_id, vendor_id, group_id, trip_id, created_at}`

## Budgets

| Method | Path | Notes |
|---|---|---|
| GET | `/budgets?year=&month=` | Each item includes `spent` and `remaining` |
| PUT | `/budgets` | Upsert `{year, month, amount, category_id?, vendor_id?}` |
| DELETE | `/budgets/{id}` | |

`Budget = {id, year, month, amount, category_id, vendor_id, spent, remaining}`

## Groups and bill splitting

| Method | Path | Notes |
|---|---|---|
| POST | `/groups` | `{name}` Ã¢â€ â€™ `201 Group` (creator becomes admin) |
| GET | `/groups` | Groups the user belongs to |
| GET | `/groups/{id}` | Includes `members: [{user_id, full_name, role}]` |
| POST | `/groups/{id}/members` | `{user_id}` or `{email}` |
| DELETE | `/groups/{id}/members/{user_id}` | |
| POST | `/groups/{id}/expenses` | Split request below Ã¢â€ â€™ `201 Expense` with `splits` |
| GET | `/groups/{id}/balances` | `{balances:[{user_id, net_amount}], settlements:[{from_user_id,to_user_id,amount}]}` (net > 0 means owed money) |
| POST | `/splits/{id}/settle` | Marks a split settled |

Split request: `{amount, spent_on, description?, vendor_id?, split_type: "equal" | "exact" | "percent", participants: [{user_id, value?}]}`
(`value` is the exact amount, or the percent, depending on `split_type`.)

## Trips

| Method | Path | Notes |
|---|---|---|
| POST | `/trips` | `{name, destination?, total_budget, start_date, end_date, group_id?}` |
| GET | `/trips` / `/trips/{id}` | Detail adds `spent`, `remaining`, `daily_burn_rate` |
| PUT / DELETE | `/trips/{id}` | |

## Dashboard

| Method | Path | Response |
|---|---|---|
| GET | `/dashboard/summary?year=&month=` | `{total_spent, total_budget, remaining, by_category:[{category_id,name,spent}], by_vendor:[...]}` |

---

# ML integration contracts

ML code lives in `ml/`. The backend exposes it under `/predict`. All endpoints require auth and use the current user's data unless stated. The backend loads models via `ml/prediction/` and returns `503 {"detail":"model_not_ready"}` if no trained model exists. Every response has `model_version` and `generated_at`.

### POST `/predict/spending-forecast`
Predicts spending for the rest of the month and the following months.
```json
// request
{ "horizon_days": 30, "category_id": null }
// response
{
  "model_version": "0.1.0",
  "generated_at": "2026-12-16T07:00:00Z",
  "daily": [{ "date": "2026-12-17", "predicted_amount": 245.50, "lower": 120.0, "upper": 410.0 }],
  "total_predicted": 7365.00
}
```

### POST `/predict/budget-overrun`
Forecasts whether a budget will be exceeded this month.
```json
// request
{ "budget_id": 12 }
// response
{
  "model_version": "0.1.0",
  "generated_at": "2026-12-16T07:00:00Z",
  "budget_id": 12,
  "budget_amount": 8000.00,
  "spent_so_far": 4100.00,
  "projected_month_end": 8650.00,
  "overrun_probability": 0.72,
  "risk_level": "high",
  "projected_exhaustion_date": "2026-12-27"
}
```
`risk_level` is `low` (<0.33), `medium` or `high` (>0.66).

### POST `/predict/anomalies`
Flags unusual expenses.
```json
// request
{ "from": "2026-12-01", "to": "2026-12-16" }
// response
{
  "model_version": "0.1.0",
  "generated_at": "2026-12-16T07:00:00Z",
  "anomalies": [
    { "expense_id": 88, "amount": 2400.00, "score": 0.91, "reason": "Amount 6x higher than usual for this vendor" }
  ]
}
```
Anomaly `score` is 0Ã¢â‚¬â€œ1, and 1 means most unusual. Also exposed as `POST /predict/anomalies/check` for a draft expense: `{amount, spent_on, category_id?, vendor_id?}` Ã¢â€ â€™ `{is_anomaly, score, reason}`.

### GET `/predict/model-status`
`{ "models": [{"name":"spending_forecast","version":"0.1.0","trained_at":"Ã¢â‚¬Â¦","ready":true}] }`

### ML code interface (in `ml/prediction/`)
Each module exposes plain functions taking pandas DataFrames and returning dicts shaped like the responses above:
`forecast_spending(expenses_df, horizon_days)`, `predict_overrun(expenses_df, budget)`, `detect_anomalies(expenses_df)`.
The backend never trains. Training scripts in `ml/training/` write artifacts to `ml/models/` (git-ignored, so they are rebuilt locally from a seed script).
