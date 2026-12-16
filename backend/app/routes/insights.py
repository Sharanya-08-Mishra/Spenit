"""Dashboard summary, statistical/rule-based smart insights, and demo seeder."""
from calendar import monthrange
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import statistics

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.seed import seed_demo_data_for_user
from app.database.session import get_db
from app.models import Category, Expense, User, Vendor
from app.routes.budgets import compute_budget_outs

router = APIRouter(tags=["insights"])


def _compute_insights(db: Session, user_id: int, year: int, month: int) -> dict:
    """Statistical & rule-based spending analytics (not a trained ML model)."""
    today = date.today()
    days_in_month = monthrange(year, month)[1]
    start = date(year, month, 1)
    end = date(year, month, days_in_month)
    elapsed_days = (
        today.day
        if (year == today.year and month == today.month)
        else days_in_month
    )
    elapsed_days = max(1, elapsed_days)

    expenses = list(
        db.scalars(
            select(Expense)
            .where(Expense.user_id == user_id, Expense.spent_on >= start, Expense.spent_on <= end)
            .order_by(Expense.spent_on.asc())
        ).all()
    )
    budgets = compute_budget_outs(db, user_id, year, month)
    cat_map = {c.id: c.name for c in db.scalars(select(Category)).all()}
    ven_map = {v.id: v.name for v in db.scalars(select(Vendor)).all()}

    total_spent = sum((float(e.amount) for e in expenses), 0.0)
    daily_avg = total_spent / elapsed_days
    projected_month_end = round(daily_avg * days_in_month, 2)

    # Daily cumulative actual + projected series for chart
    by_day: dict[int, float] = defaultdict(float)
    for e in expenses:
        by_day[e.spent_on.day] += float(e.amount)

    projection_series = []
    cum = 0.0
    for d in range(1, days_in_month + 1):
        dt_str = date(year, month, d).isoformat()
        if d <= elapsed_days:
            cum += by_day[d]
            projection_series.append(
                {"day": d, "date": dt_str, "actual": round(cum, 2), "projected": round(cum, 2)}
            )
        else:
            proj = cum + daily_avg * (d - elapsed_days)
            projection_series.append(
                {"day": d, "date": dt_str, "actual": None, "projected": round(proj, 2)}
            )

    # Unusual spending detection (statistical: z-score & median multiplier)
    amounts = [float(e.amount) for e in expenses]
    anomalies = []
    if len(amounts) >= 4:
        med = statistics.median(amounts)
        mean = statistics.mean(amounts)
        stdev = statistics.stdev(amounts) if len(amounts) > 1 else 0.0
        for e in expenses:
            amt = float(e.amount)
            z = (amt - mean) / stdev if stdev > 0 else 0.0
            ratio = (amt / med) if med > 0 else 0.0
            if z >= 1.8 or (med > 0 and ratio >= 3.0 and amt >= 500):
                score = min(0.99, round(max(z / 4.0, min(ratio / 6.0, 0.95)), 2))
                anomalies.append(
                    {
                        "expense_id": e.id,
                        "amount": amt,
                        "spent_on": e.spent_on.isoformat(),
                        "description": e.description or "Expense",
                        "category_name": cat_map.get(e.category_id, "Uncategorized"),
                        "vendor_name": ven_map.get(e.vendor_id),
                        "score": score,
                        "reason": f"₹{amt:,.0f} is {ratio:.1f}x your typical median expense (₹{med:,.0f})",
                    }
                )
        anomalies.sort(key=lambda x: x["score"], reverse=True)

    # Budget overrun warnings
    overrun_warnings = []
    for b in budgets:
        b_amt = float(b.amount)
        b_spent = float(b.spent)
        b_proj = round((b_spent / elapsed_days) * days_in_month, 2)
        ratio = b_proj / b_amt if b_amt > 0 else 0.0
        if ratio >= 1.0:
            risk = "high"
            prob = min(0.95, round(0.65 + (ratio - 1.0) * 0.5, 2))
        elif ratio >= 0.85:
            risk = "medium"
            prob = round(0.4 + (ratio - 0.85) * 1.5, 2)
        else:
            risk = "low"
            prob = round(max(0.05, ratio * 0.35), 2)

        exhaustion_date = None
        if b_spent > 0 and b_amt > b_spent:
            rate = b_spent / elapsed_days
            days_left = int((b_amt - b_spent) / rate) if rate > 0 else 999
            if days_left <= (days_in_month - elapsed_days):
                exhaustion_date = (date(year, month, elapsed_days) + timedelta(days=days_left)).isoformat()
        elif b_spent >= b_amt:
            exhaustion_date = date(year, month, elapsed_days).isoformat()

        label = (
            b.vendor_name
            or b.category_name
            or "Overall Monthly Budget"
        )
        overrun_warnings.append(
            {
                "budget_id": b.id,
                "label": label,
                "scope": "campus_vendor" if b.vendor_id else ("category" if b.category_id else "overall"),
                "budget_amount": b_amt,
                "spent_so_far": b_spent,
                "projected_month_end": b_proj,
                "overrun_probability": prob,
                "risk_level": risk,
                "projected_exhaustion_date": exhaustion_date,
            }
        )

    overrun_warnings.sort(key=lambda x: x["overrun_probability"], reverse=True)

    return {
        "engine": "statistical_rules",
        "disclaimer": "Computed using statistical burn-rate projection and z-score/median anomaly detection (not a trained ML model).",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "year": year,
        "month": month,
        "elapsed_days": elapsed_days,
        "days_in_month": days_in_month,
        "total_spent": round(total_spent, 2),
        "daily_average": round(daily_avg, 2),
        "projected_month_end": projected_month_end,
        "projection_series": projection_series,
        "anomalies": anomalies,
        "overrun_warnings": overrun_warnings,
    }


@router.get("/dashboard/summary")
def dashboard_summary(
    year: int = Query(default_factory=lambda: date.today().year),
    month: int = Query(default_factory=lambda: date.today().month),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    days_in_month = monthrange(year, month)[1]
    start = date(year, month, 1)
    end = date(year, month, days_in_month)

    expenses = list(
        db.scalars(
            select(Expense)
            .where(Expense.user_id == user.id, Expense.spent_on >= start, Expense.spent_on <= end)
            .order_by(Expense.spent_on.desc(), Expense.id.desc())
        ).all()
    )
    budgets = compute_budget_outs(db, user.id, year, month)
    cat_map = {c.id: c.name for c in db.scalars(select(Category)).all()}
    ven_map = {v.id: v.name for v in db.scalars(select(Vendor)).all()}

    total_spent = sum((e.amount for e in expenses), Decimal("0.00"))
    overall_budget = next((b for b in budgets if b.category_id is None and b.vendor_id is None), None)
    total_budget = overall_budget.amount if overall_budget else Decimal("0.00")
    remaining = total_budget - total_spent if overall_budget else Decimal("0.00")

    by_cat: dict[int | None, Decimal] = defaultdict(lambda: Decimal("0.00"))
    by_ven: dict[int, Decimal] = defaultdict(lambda: Decimal("0.00"))
    by_day: dict[str, Decimal] = defaultdict(lambda: Decimal("0.00"))
    campus_spent = Decimal("0.00")

    for e in expenses:
        by_cat[e.category_id] += e.amount
        by_day[e.spent_on.isoformat()] += e.amount
        if e.vendor_id is not None:
            by_ven[e.vendor_id] += e.amount
            campus_spent += e.amount

    insights = _compute_insights(db, user.id, year, month)
    high_risk = sum(1 for w in insights["overrun_warnings"] if w["risk_level"] in ("high", "medium"))

    return {
        "year": year,
        "month": month,
        "total_spent": float(total_spent),
        "total_budget": float(total_budget),
        "remaining": float(remaining),
        "campus_spent": float(campus_spent),
        "projected_month_end": insights["projected_month_end"],
        "alerts_count": len(insights["anomalies"]) + high_risk,
        "by_category": sorted(
            [
                {"category_id": cid, "name": cat_map.get(cid, "Other"), "spent": float(amt)}
                for cid, amt in by_cat.items()
            ],
            key=lambda x: x["spent"],
            reverse=True,
        ),
        "by_vendor": sorted(
            [
                {"vendor_id": vid, "name": ven_map.get(vid, "Campus Vendor"), "spent": float(amt)}
                for vid, amt in by_ven.items()
            ],
            key=lambda x: x["spent"],
            reverse=True,
        ),
        "daily_trend": [
            {"date": dt, "amount": float(amt)} for dt, amt in sorted(by_day.items())
        ],
        "campus_budgets": [b.model_dump() for b in budgets if b.vendor_id is not None],
        "recent_expenses": [
            {
                "id": e.id,
                "amount": float(e.amount),
                "spent_on": e.spent_on.isoformat(),
                "description": e.description or "Expense",
                "category_name": cat_map.get(e.category_id, "Other"),
                "vendor_name": ven_map.get(e.vendor_id),
            }
            for e in expenses[:6]
        ],
    }


@router.get("/insights/overview")
def insights_overview(
    year: int = Query(default_factory=lambda: date.today().year),
    month: int = Query(default_factory=lambda: date.today().month),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return _compute_insights(db, user.id, year, month)


@router.post("/demo/seed")
def seed_demo(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return seed_demo_data_for_user(db, user)
