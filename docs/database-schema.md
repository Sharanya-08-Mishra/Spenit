# Database Schema

SQLite via SQLAlchemy 2.x. Source of truth: [`backend/app/models/__init__.py`](../backend/app/models/__init__.py).
Tables are created at startup (`init_db()`); migrations (Alembic) are a later decision. Foreign keys are enforced (`PRAGMA foreign_keys=ON`).
Money is INR, stored as **integer paise** (custom `Money` type in `backend/app/database/types.py`) because SQLite has no exact decimal type. Python code always sees `decimal.Decimal` with 2 places; passing a `float` raises an error. Never use floats for amounts in services or API schemas (use `Decimal`). Timestamps are UTC.

## Entity relationships

```mermaid
erDiagram
    users ||--o{ expenses : "pays"
    users ||--o{ budgets : "owns"
    users ||--o{ categories : "custom"
    users ||--o{ group_members : "joins"
    users ||--o{ expense_splits : "owes"
    groups ||--o{ group_members : "has"
    groups ||--o{ expenses : "contains"
    groups ||--o{ trips : "plans"
    categories ||--o{ expenses : "classifies"
    categories ||--o{ budgets : "limits"
    vendors ||--o{ expenses : "at"
    vendors ||--o{ budgets : "limits"
    trips ||--o{ expenses : "funds"
    expenses ||--o{ expense_splits : "split into"
```

## Tables

| Table | Key columns | Constraints |
|---|---|---|
| `users` | id, email, full_name, student_id, hashed_password, created_at | `email` unique; `student_id` unique (nullable) |
| `categories` | id, user_id (NULL = system default), name, icon | unique (`COALESCE(user_id,0)`, `name`) via an index, so system categories (NULL user) are unique too; user delete cascades |
| `vendors` | id, name, vendor_type, location, is_active | `name` unique |
| `budgets` | id, user_id, category_id?, vendor_id?, year, month, amount | `amount > 0`; `month` 1-12; unique (user, year, month, `COALESCE(category,0)`, `COALESCE(vendor,0)`) via an index, because SQLite treats NULLs as distinct in plain UNIQUE constraints. Both NULL = overall monthly budget; `vendor_id` set = campus vendor budget |
| `expenses` | id, user_id (payer), category_id?, vendor_id?, group_id?, trip_id?, amount, description, spent_on, created_at | `amount > 0`; index (`user_id`,`spent_on`) |
| `groups` | id, name, created_by, created_at | |
| `group_members` | id, group_id, user_id, role (`admin`/`member`), joined_at | unique (`group_id`,`user_id`); cascade with group/user |
| `expense_splits` | id, expense_id, user_id, share_amount, is_settled | unique (`expense_id`,`user_id`); `share_amount >= 0`; cascade with expense |
| `trips` | id, group_id?, created_by, name, destination, total_budget, start_date, end_date | `total_budget > 0`; `end_date >= start_date`; group delete sets NULL |

## Business rules (enforced in the service layer, not the DB)

The database enforces foreign keys, uniqueness, positive amounts and valid dates. SQLite cannot express the cross-row rules below, so services must check them inside one transaction:

- A group expense must have `group_id`. The sum of its `expense_splits.share_amount` must equal `expenses.amount`.
- Every split user must be a member of the group.
- Expenses linked to a `trip_id` count toward `trips.total_budget`.
- The balance a member owes the payer is the sum of their unsettled split amounts. The payer's own split is created already settled.
- The `expenses` list endpoints are always scoped to the authenticated user (own expenses plus splits).

## Notes for ML

Training and prediction read `expenses` (amount, spent_on, category, vendor, user). Keep column names stable. Changes must be agreed in a PR that updates this document.
