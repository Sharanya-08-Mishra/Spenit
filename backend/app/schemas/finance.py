"""Pydantic schemas for core Spenit finance features."""
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _check_money(v: Decimal) -> Decimal:
    if isinstance(v, float):
        v = Decimal(str(v))
    if v.as_tuple().exponent < -2:
        raise ValueError("Amount can have at most 2 decimal places")
    return v


# --- Categories & Vendors ---
class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    icon: str | None = Field(default=None, max_length=40)


class CategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    icon: str | None
    is_system: bool = False


class VendorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    vendor_type: str = Field(default="cafeteria", max_length=30)
    location: str | None = Field(default=None, max_length=120)


class VendorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    vendor_type: str | None = Field(default=None, max_length=30)
    location: str | None = Field(default=None, max_length=120)
    is_active: bool | None = None


class VendorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    vendor_type: str
    location: str | None
    is_active: bool


# --- Expenses ---
class ExpenseCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    spent_on: date
    description: str | None = Field(default=None, max_length=300)
    category_id: int | None = None
    vendor_id: int | None = None
    group_id: int | None = None
    trip_id: int | None = None

    @field_validator("amount")
    @classmethod
    def _v_amount(cls, v: Decimal) -> Decimal:
        return _check_money(v)


class ExpenseUpdate(BaseModel):
    amount: Decimal | None = Field(default=None, gt=0)
    spent_on: date | None = None
    description: str | None = Field(default=None, max_length=300)
    category_id: int | None = None
    vendor_id: int | None = None
    trip_id: int | None = None

    @field_validator("amount")
    @classmethod
    def _v_amount(cls, v: Decimal | None) -> Decimal | None:
        return _check_money(v) if v is not None else None


class ExpenseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    amount: Decimal
    spent_on: date
    description: str | None
    category_id: int | None
    vendor_id: int | None
    group_id: int | None
    trip_id: int | None
    created_at: datetime
    category_name: str | None = None
    vendor_name: str | None = None
    trip_name: str | None = None


# --- Budgets ---
class BudgetUpsert(BaseModel):
    year: int = Field(ge=2020, le=2100)
    month: int = Field(ge=1, le=12)
    amount: Decimal = Field(gt=0)
    category_id: int | None = None
    vendor_id: int | None = None

    @field_validator("amount")
    @classmethod
    def _v_amount(cls, v: Decimal) -> Decimal:
        return _check_money(v)


class BudgetOut(BaseModel):
    id: int
    year: int
    month: int
    amount: Decimal
    category_id: int | None
    vendor_id: int | None
    category_name: str | None = None
    vendor_name: str | None = None
    spent: Decimal
    remaining: Decimal
    percent_used: float


# --- Groups & Splits ---
class GroupCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class GroupMemberAdd(BaseModel):
    email: str | None = None
    user_id: int | None = None
    full_name: str | None = None  # optional: auto-create demo friend if email not found


class GroupMemberOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    role: str


class SplitParticipant(BaseModel):
    user_id: int
    value: Decimal | None = None


class GroupExpenseCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    spent_on: date
    description: str | None = Field(default=None, max_length=300)
    category_id: int | None = None
    vendor_id: int | None = None
    split_type: Literal["equal", "exact", "percent"] = "equal"
    participants: list[SplitParticipant] = Field(min_length=1)

    @field_validator("amount")
    @classmethod
    def _v_amount(cls, v: Decimal) -> Decimal:
        return _check_money(v)


class SplitOut(BaseModel):
    id: int
    expense_id: int
    user_id: int
    user_name: str
    share_amount: Decimal
    is_settled: bool


class GroupExpenseOut(BaseModel):
    id: int
    payer_id: int
    payer_name: str
    amount: Decimal
    spent_on: date
    description: str | None
    splits: list[SplitOut]


class GroupOut(BaseModel):
    id: int
    name: str
    created_by: int
    created_at: datetime
    member_count: int = 0
    total_spent: Decimal = Decimal("0.00")


class GroupDetailOut(GroupOut):
    members: list[GroupMemberOut]
    expenses: list[GroupExpenseOut]


# --- Trips ---
class TripCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    destination: str | None = Field(default=None, max_length=120)
    total_budget: Decimal = Field(gt=0)
    start_date: date
    end_date: date
    group_id: int | None = None

    @field_validator("total_budget")
    @classmethod
    def _v_budget(cls, v: Decimal) -> Decimal:
        return _check_money(v)


class TripUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    destination: str | None = Field(default=None, max_length=120)
    total_budget: Decimal | None = Field(default=None, gt=0)
    start_date: date | None = None
    end_date: date | None = None


class TripExpenseItem(BaseModel):
    id: int
    amount: Decimal
    spent_on: date
    description: str | None
    category_id: int | None
    category_name: str | None


class TripOut(BaseModel):
    id: int
    name: str
    destination: str | None
    total_budget: Decimal
    start_date: date
    end_date: date
    group_id: int | None
    spent: Decimal
    remaining: Decimal
    daily_burn_rate: Decimal
    percent_used: float
    budget_status: str = "ok"  # ok | approaching | exceeded
    expenses: list[TripExpenseItem] = []
