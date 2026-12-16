from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models import Category, Expense, Trip, User, Vendor
from app.schemas.finance import ExpenseCreate, ExpenseOut, ExpenseUpdate

router = APIRouter(prefix="/expenses", tags=["expenses"])


def _enrich(db: Session, expenses: list[Expense]) -> list[ExpenseOut]:
    cat_map = {c.id: c.name for c in db.scalars(select(Category)).all()}
    ven_map = {v.id: v.name for v in db.scalars(select(Vendor)).all()}
    trip_map = {t.id: t.name for t in db.scalars(select(Trip)).all()}
    return [
        ExpenseOut(
            id=e.id,
            user_id=e.user_id,
            amount=e.amount,
            spent_on=e.spent_on,
            description=e.description,
            category_id=e.category_id,
            vendor_id=e.vendor_id,
            group_id=e.group_id,
            trip_id=e.trip_id,
            created_at=e.created_at,
            category_name=cat_map.get(e.category_id),
            vendor_name=ven_map.get(e.vendor_id),
            trip_name=trip_map.get(e.trip_id),
        )
        for e in expenses
    ]


@router.get("", response_model=list[ExpenseOut])
def list_expenses(
    from_date: date | None = Query(default=None, alias="from"),
    to_date: date | None = Query(default=None, alias="to"),
    category_id: int | None = None,
    vendor_id: int | None = None,
    group_id: int | None = None,
    trip_id: int | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = select(Expense).where(Expense.user_id == user.id)
    if from_date:
        q = q.where(Expense.spent_on >= from_date)
    if to_date:
        q = q.where(Expense.spent_on <= to_date)
    if category_id is not None:
        q = q.where(Expense.category_id == category_id)
    if vendor_id is not None:
        q = q.where(Expense.vendor_id == vendor_id)
    if group_id is not None:
        q = q.where(Expense.group_id == group_id)
    if trip_id is not None:
        q = q.where(Expense.trip_id == trip_id)
    rows = db.scalars(q.order_by(Expense.spent_on.desc(), Expense.id.desc())).all()
    return _enrich(db, list(rows))


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
def create_expense(
    payload: ExpenseCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exp = Expense(
        user_id=user.id,
        amount=payload.amount,
        spent_on=payload.spent_on,
        description=payload.description.strip() if payload.description else None,
        category_id=payload.category_id,
        vendor_id=payload.vendor_id,
        group_id=payload.group_id,
        trip_id=payload.trip_id,
    )
    db.add(exp)
    db.commit()
    db.refresh(exp)
    return _enrich(db, [exp])[0]


@router.put("/{expense_id}", response_model=ExpenseOut)
def update_expense(
    expense_id: int,
    payload: ExpenseUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exp = db.get(Expense, expense_id)
    if not exp or exp.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")
    for field in ("amount", "spent_on", "description", "category_id", "vendor_id", "trip_id"):
        val = getattr(payload, field)
        if val is not None:
            setattr(exp, field, val)
    db.commit()
    db.refresh(exp)
    return _enrich(db, [exp])[0]


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    exp = db.get(Expense, expense_id)
    if not exp or exp.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Expense not found")
    db.delete(exp)
    db.commit()
