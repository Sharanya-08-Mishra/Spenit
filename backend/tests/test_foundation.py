from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from app.database.session import SessionLocal, engine, init_db
from app.main import app
from app.models import Budget, Category, Expense, Group, User

EXPECTED_TABLES = {
    "users", "categories", "vendors", "budgets", "expenses",
    "groups", "group_members", "expense_splits", "trips",
}


@pytest.fixture(scope="module", autouse=True)
def _db():
    init_db()


def _user(db, email="a@woxsen.edu.in"):
    u = User(email=email, full_name="A", hashed_password="x")
    db.add(u)
    db.flush()
    return u


def test_health_endpoint():
    with TestClient(app) as client:
        res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_cors_allows_local_frontend():
    with TestClient(app) as client:
        res = client.get("/api/v1/health", headers={"Origin": "http://localhost:5173"})
    assert res.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_init_db_creates_all_tables():
    assert EXPECTED_TABLES <= set(inspect(engine).get_table_names())


def test_money_is_exact():
    with SessionLocal() as db:
        u = _user(db, "money@woxsen.edu.in")
        g = Group(name="g", created_by=u.id)
        db.add(g)
        db.flush()
        e = Expense(user_id=u.id, amount=Decimal("0.10") + Decimal("0.20"), spent_on=date.today())
        db.add(e)
        db.flush()
        db.expire_all()
        assert db.get(Expense, e.id).amount == Decimal("0.30")
        db.rollback()


def test_float_money_rejected():
    with SessionLocal() as db:
        u = _user(db, "float@woxsen.edu.in")
        db.add(Expense(user_id=u.id, amount=0.1, spent_on=date.today()))
        with pytest.raises(Exception):
            db.flush()
        db.rollback()


def test_foreign_keys_enforced():
    with SessionLocal() as db:
        db.add(Expense(user_id=9999, amount=Decimal("1"), spent_on=date.today()))
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()


def test_non_positive_amount_rejected():
    with SessionLocal() as db:
        u = _user(db, "neg@woxsen.edu.in")
        db.add(Expense(user_id=u.id, amount=Decimal("0"), spent_on=date.today()))
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()


def test_overall_budget_unique_despite_nulls():
    with SessionLocal() as db:
        u = _user(db, "budget@woxsen.edu.in")
        db.add(Budget(user_id=u.id, year=2026, month=12, amount=Decimal("5000")))
        db.flush()
        db.add(Budget(user_id=u.id, year=2026, month=12, amount=Decimal("6000")))
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()


def test_system_category_names_unique():
    with SessionLocal() as db:
        db.add(Category(user_id=None, name="Food"))
        db.flush()
        db.add(Category(user_id=None, name="Food"))
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
