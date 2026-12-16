from calendar import monthrange
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models import Budget, Category, Expense, User, Vendor
from app.schemas.finance import BudgetOut, BudgetUpsert

router = APIRouter(prefix="/budgets", tags=["budgets"])


def compute_budget_outs(db: Session, user_id: int, year: int, month: int) -> list[BudgetOut]:
    start = date(year, month, 1)
    end = date(year, month, monthrange(year, month)[1])
    budgets = db.scalars(
        select(Budget).where(Budget.user_id == user_id, Budget.year == year, Budget.month == month)
    ).all()
    expenses = db.scalars(
        select(Expense).where(
            Expense.user_id == user_id, Expense.spent_on >= start, Expense.spent_on <= end
        )
    ).all()
    cat_map = {c.id: c.name for c in db.scalars(select(Category)).all()}
    ven_map = {v.id: v.name for v in db.scalars(select(Vendor)).all()}

    result: list[BudgetOut] = []
    for b in budgets:
        spent = Decimal("0.00")
        for e in expenses:
            if b.category_id is not None and e.category_id != b.category_id:
                continue
            if b.vendor_id is not None and e.vendor_id != b.vendor_id:
                continue
            spent += e.amount
        remaining = b.amount - spent
        pct = float((spent / b.amount) * 100) if b.amount > 0 else 0.0
        result.append(
            BudgetOut(
                id=b.id,
                year=b.year,
                month=b.month,
                amount=b.amount,
                category_id=b.category_id,
                vendor_id=b.vendor_id,
                category_name=cat_map.get(b.category_id),
                vendor_name=ven_map.get(b.vendor_id),
                spent=spent,
                remaining=remaining,
                percent_used=round(pct, 1),
            )
        )
    return result


@router.get("", response_model=list[BudgetOut])
def list_budgets(
    year: int = Query(default_factory=lambda: date.today().year),
    month: int = Query(default_factory=lambda: date.today().month),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return compute_budget_outs(db, user.id, year, month)


@router.put("", response_model=BudgetOut)
def upsert_budget(
    payload: BudgetUpsert,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = select(Budget).where(
        Budget.user_id == user.id,
        Budget.year == payload.year,
        Budget.month == payload.month,
        Budget.category_id.is_(None)
        if payload.category_id is None
        else Budget.category_id == payload.category_id,
        Budget.vendor_id.is_(None)
        if payload.vendor_id is None
        else Budget.vendor_id == payload.vendor_id,
    )
    b = db.scalar(q)
    if b:
        b.amount = payload.amount
    else:
        b = Budget(
            user_id=user.id,
            year=payload.year,
            month=payload.month,
            amount=payload.amount,
            category_id=payload.category_id,
            vendor_id=payload.vendor_id,
        )
        db.add(b)
    db.commit()
    db.refresh(b)
    outs = compute_budget_outs(db, user.id, payload.year, payload.month)
    return next(o for o in outs if o.id == b.id)


@router.delete("/{budget_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_budget(
    budget_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    b = db.get(Budget, budget_id)
    if not b or b.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Budget not found")
    db.delete(b)
    db.commit()
