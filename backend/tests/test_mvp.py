from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import app

API = "/api/v1"


@pytest.fixture()
def auth_client():
    with TestClient(app) as c:
        email = f"mvp_{id(c)}@woxsen.edu.in"
        c.post(f"{API}/auth/register", json={"email": email, "full_name": "MVP Student", "password": "Passw0rd1"})
        token = c.post(f"{API}/auth/login", json={"email": email, "password": "Passw0rd1"}).json()["access_token"]
        yield c, {"Authorization": f"Bearer {token}"}


def test_mvp_end_to_end_flow(auth_client):
    c, h = auth_client
    # 1. Seeded categories & actual Woxsen campus vendors
    cats = c.get(f"{API}/categories", headers=h).json()
    vendors = c.get(f"{API}/vendors", headers=h).json()
    assert len(cats) >= 5
    vmap = {v["name"]: v["vendor_type"] for v in vendors}
    for name in ("Blue Embers", "New Embers", "Cup of Joe", "Rice", "Ink and Water"):
        assert vmap.get(name) == "Food and Beverages"
    assert vmap.get("Wonder Wash") == "Laundry"

    vid = next(v["id"] for v in vendors if v["name"] == "Blue Embers")

    # 3. Budgets (overall + campus vendor)
    today = date.today()
    b1 = c.put(f"{API}/budgets", json={"year": today.year, "month": today.month, "amount": "10000.00"}, headers=h)
    assert b1.status_code == 200
    b2 = c.put(
        f"{API}/budgets",
        json={"year": today.year, "month": today.month, "amount": "2000.00", "vendor_id": vid},
        headers=h,
    )
    assert b2.status_code == 200

    # 4. Expenses
    e1 = c.post(
        f"{API}/expenses",
        json={"amount": "250.50", "spent_on": today.isoformat(), "description": "Lunch", "category_id": cats[0]["id"], "vendor_id": vid},
        headers=h,
    )
    assert e1.status_code == 201
    assert len(c.get(f"{API}/expenses", headers=h).json()) == 1

    # 5. Demo seeder + Dashboard + Statistical Insights
    seed = c.post(f"{API}/demo/seed", headers=h)
    assert seed.status_code == 200
    dash = c.get(f"{API}/dashboard/summary", headers=h).json()
    assert dash["total_spent"] > 0
    assert dash["campus_spent"] > 0
    ins = c.get(f"{API}/insights/overview", headers=h).json()
    assert ins["engine"] == "statistical_rules"
    assert ins["projected_month_end"] > 0
    assert len(ins["anomalies"]) >= 1
    assert len(ins["overrun_warnings"]) >= 1

    # 6. Groups & bill splitting
    g = c.post(f"{API}/groups", json={"name": "Study Group"}, headers=h).json()
    m = c.post(
        f"{API}/groups/{g['id']}/members",
        json={"email": "friend_mvp@woxsen.edu.in", "full_name": "Friend One"},
        headers=h,
    ).json()
    detail = c.get(f"{API}/groups/{g['id']}", headers=h).json()
    me_id = next(x["user_id"] for x in detail["members"] if x["role"] == "admin")
    ge = c.post(
        f"{API}/groups/{g['id']}/expenses",
        json={
            "amount": "600.00",
            "spent_on": today.isoformat(),
            "description": "Dinner",
            "split_type": "equal",
            "participants": [{"user_id": me_id}, {"user_id": m["user_id"]}],
        },
        headers=h,
    )
    assert ge.status_code == 201
    bal = c.get(f"{API}/groups/{g['id']}/balances", headers=h).json()
    assert len(bal["settlements"]) == 1
    assert bal["settlements"][0]["amount"] == 300.0

    # 7. Trips
    t = c.post(
        f"{API}/trips",
        json={
            "name": "Goa Trip",
            "destination": "Goa",
            "total_budget": "8000.00",
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=3)).isoformat(),
        },
        headers=h,
    )
    assert t.status_code == 201
    assert len(c.get(f"{API}/trips", headers=h).json()) >= 1
