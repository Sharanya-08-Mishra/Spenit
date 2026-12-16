from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models import Category, Expense, Trip, User
from app.schemas.finance import TripCreate, TripExpenseItem, TripOut, TripUpdate

router = APIRouter(prefix="/trips", tags=["trips"])


def _to_trip_out(db: Session, trip: Trip) -> TripOut:
    expenses = list(
        db.scalars(
            select(Expense)
            .where(Expense.trip_id == trip.id, Expense.user_id == trip.created_by)
            .order_by(Expense.spent_on.desc(), Expense.id.desc())
        ).all()
    )
    cat_map = {c.id: c.name for c in db.scalars(select(Category)).all()}
    spent = sum((e.amount for e in expenses), Decimal("0.00"))
    remaining = trip.total_budget - spent
    days = max(1, (min(date.today(), trip.end_date) - trip.start_date).days + 1)
    burn = (spent / Decimal(days)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    pct = float((spent / trip.total_budget) * 100) if trip.total_budget > 0 else 0.0
    if pct > 100:
        b_status = "exceeded"
    elif pct >= 80:
        b_status = "approaching"
    else:
        b_status = "ok"
    return TripOut(
        id=trip.id,
        name=trip.name,
        destination=trip.destination,
        total_budget=trip.total_budget,
        start_date=trip.start_date,
        end_date=trip.end_date,
        group_id=trip.group_id,
        spent=spent,
        remaining=remaining,
        daily_burn_rate=burn,
        percent_used=round(pct, 1),
        budget_status=b_status,
        expenses=[
            TripExpenseItem(
                id=e.id,
                amount=e.amount,
                spent_on=e.spent_on,
                description=e.description,
                category_id=e.category_id,
                category_name=cat_map.get(e.category_id, "Miscellaneous"),
            )
            for e in expenses
        ],
    )


@router.get("", response_model=list[TripOut])
def list_trips(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    trips = db.scalars(
        select(Trip).where(Trip.created_by == user.id).order_by(Trip.start_date.desc())
    ).all()
    return [_to_trip_out(db, t) for t in trips]


@router.post("", response_model=TripOut, status_code=status.HTTP_201_CREATED)
def create_trip(
    payload: TripCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if payload.end_date < payload.start_date:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "End date must be on or after start date")
    trip = Trip(
        created_by=user.id,
        group_id=payload.group_id,
        name=payload.name.strip(),
        destination=payload.destination.strip() if payload.destination else None,
        total_budget=payload.total_budget,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )
    db.add(trip)
    db.commit()
    db.refresh(trip)
    return _to_trip_out(db, trip)


@router.put("/{trip_id}", response_model=TripOut)
def update_trip(
    trip_id: int,
    payload: TripUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    trip = db.get(Trip, trip_id)
    if not trip or trip.created_by != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    for field in ("name", "destination", "total_budget", "start_date", "end_date"):
        val = getattr(payload, field)
        if val is not None:
            setattr(trip, field, val)
    if trip.end_date < trip.start_date:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "End date must be on or after start date")
    db.commit()
    db.refresh(trip)
    return _to_trip_out(db, trip)


@router.delete("/{trip_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trip(
    trip_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    trip = db.get(Trip, trip_id)
    if not trip or trip.created_by != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Trip not found")
    db.delete(trip)
    db.commit()
