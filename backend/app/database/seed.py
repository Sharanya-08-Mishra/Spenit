"""Default catalog seeding and synthetic demo data generator for Woxsen students."""
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import (
    Budget,
    Category,
    Expense,
    ExpenseSplit,
    Group,
    GroupMember,
    Trip,
    User,
    Vendor,
)

DEFAULT_CATEGORIES = [
    ("Food & Dining", "utensils"),
    ("Campus Spending", "coffee"),
    ("Laundry", "shirt"),
    ("Transport", "car"),
    ("Accommodation", "bed"),
    ("Academics & Books", "book"),
    ("Entertainment", "film"),
    ("Shopping", "shopping-bag"),
    ("Hostel & Utilities", "home"),
    ("Miscellaneous", "tag"),
]

# Actual Woxsen University campus vendors
WOXSEN_VENDORS = [
    ("Blue Embers", "Food and Beverages", "Woxsen Campus"),
    ("New Embers", "Food and Beverages", "Woxsen Campus"),
    ("Cup of Joe", "Food and Beverages", "Woxsen Campus"),
    ("Rice", "Food and Beverages", "Woxsen Campus"),
    ("Ink and Water", "Food and Beverages", "Woxsen Campus"),
    ("Wonder Wash", "Laundry", "Woxsen Campus"),
]

# In-place rename map from old placeholder demo vendors -> actual Woxsen vendors
# so existing expenses.vendor_id and budgets.vendor_id references are preserved.
_LEGACY_VENDOR_MIGRATION = {
    "Main Campus Cafeteria (Demo)": ("Blue Embers", "Food and Beverages", "Woxsen Campus"),
    "Student Food Court (Demo)": ("New Embers", "Food and Beverages", "Woxsen Campus"),
    "Late Night Canteen (Demo)": ("Cup of Joe", "Food and Beverages", "Woxsen Campus"),
    "Campus Coffee Kiosk (Demo)": ("Rice", "Food and Beverages", "Woxsen Campus"),
}


def seed_defaults(db: Session) -> None:
    """Seed system categories and actual Woxsen campus vendors without resetting data."""
    # Rename legacy "Campus Cafeteria" system category to "Campus Spending" in place if present
    legacy_cat = db.scalar(
        select(Category).where(Category.user_id.is_(None), Category.name == "Campus Cafeteria")
    )
    if legacy_cat:
        existing_cs = db.scalar(
            select(Category).where(Category.user_id.is_(None), Category.name == "Campus Spending")
        )
        if not existing_cs:
            legacy_cat.name = "Campus Spending"
            db.flush()

    existing_cats = {
        c.name for c in db.scalars(select(Category).where(Category.user_id.is_(None))).all()
    }
    for name, icon in DEFAULT_CATEGORIES:
        if name not in existing_cats:
            db.add(Category(user_id=None, name=name, icon=icon))

    # Migrate legacy placeholder vendors in place to preserve FK references
    all_vendors = list(db.scalars(select(Vendor)).all())
    by_name = {v.name: v for v in all_vendors}
    for old_name, (new_name, vtype, loc) in _LEGACY_VENDOR_MIGRATION.items():
        if old_name in by_name:
            if new_name in by_name:
                # Target already exists; deactivate placeholder only
                by_name[old_name].is_active = False
            else:
                v = by_name[old_name]
                v.name = new_name
                v.vendor_type = vtype
                v.location = loc
                v.is_active = True
                by_name[new_name] = v
                del by_name[old_name]
    db.flush()

    # Ensure all 6 actual Woxsen vendors exist and have the right category
    for name, vtype, loc in WOXSEN_VENDORS:
        if name in by_name:
            v = by_name[name]
            v.vendor_type = vtype
            v.location = v.location or loc
            v.is_active = True
        else:
            db.add(Vendor(name=name, vendor_type=vtype, location=loc, is_active=True))

    db.commit()


def seed_demo_data_for_user(db: Session, user: User) -> dict:
    """Populate realistic, clearly labelled synthetic demo data for the current user."""
    seed_defaults(db)
    today = date.today()
    year, month = today.year, today.month

    cats = {c.name: c for c in db.scalars(select(Category).where(Category.user_id.is_(None))).all()}
    vendors = {v.name: v for v in db.scalars(select(Vendor).where(Vendor.is_active.is_(True))).all()}

    def _upsert_budget(amount: Decimal, cat_id=None, vendor_id=None):
        q = select(Budget).where(
            Budget.user_id == user.id,
            Budget.year == year,
            Budget.month == month,
            Budget.category_id.is_(None) if cat_id is None else Budget.category_id == cat_id,
            Budget.vendor_id.is_(None) if vendor_id is None else Budget.vendor_id == vendor_id,
        )
        b = db.scalar(q)
        if b:
            b.amount = amount
        else:
            db.add(
                Budget(
                    user_id=user.id,
                    year=year,
                    month=month,
                    amount=amount,
                    category_id=cat_id,
                    vendor_id=vendor_id,
                )
            )

    _upsert_budget(Decimal("12000.00"))
    for vname, limit in [
        ("Blue Embers", Decimal("2500.00")),
        ("New Embers", Decimal("2000.00")),
        ("Cup of Joe", Decimal("1500.00")),
        ("Wonder Wash", Decimal("800.00")),
    ]:
        if vname in vendors:
            _upsert_budget(limit, vendor_id=vendors[vname].id)
    if "Transport" in cats:
        _upsert_budget(Decimal("2000.00"), cat_id=cats["Transport"].id)

    existing_demo = db.scalar(
        select(Expense).where(
            Expense.user_id == user.id,
            Expense.description.like("%(Demo)%"),
        )
    )
    created_expenses = 0
    if not existing_demo:
        def _vid(name: str):
            return vendors[name].id if name in vendors else None

        def _day(offset: int) -> date:
            d = today - timedelta(days=offset)
            if d.month != month:
                return date(year, month, 1)
            return d

        sample_rows = [
            (Decimal("240.00"), _day(14), "Lunch combo (Demo)", "Campus Spending", _vid("Blue Embers"), None),
            (Decimal("160.00"), _day(13), "Cold coffee & croissant (Demo)", "Campus Spending", _vid("Cup of Joe"), None),
            (Decimal("320.00"), _day(12), "Dinner bowl (Demo)", "Food & Dining", _vid("New Embers"), None),
            (Decimal("210.00"), _day(11), "Shuttle pass top-up (Demo)", "Transport", None, None),
            (Decimal("250.00"), _day(10), "Weekly laundry wash & fold (Demo)", "Laundry", _vid("Wonder Wash"), None),
            (Decimal("450.00"), _day(9), "Course textbook printouts (Demo)", "Academics & Books", None, None),
            (Decimal("210.00"), _day(8), "Rice bowl lunch (Demo)", "Campus Spending", _vid("Rice"), None),
            (Decimal("280.00"), _day(7), "Evening snacks with friends (Demo)", "Food & Dining", _vid("Ink and Water"), None),
            (Decimal("260.00"), _day(3), "Grill meal (Demo)", "Campus Spending", _vid("Blue Embers"), None),
            (Decimal("220.00"), _day(2), "Laundry & ironing (Demo)", "Laundry", _vid("Wonder Wash"), None),
            (Decimal("310.00"), _day(1), "Dinner with batchmates (Demo)", "Food & Dining", _vid("New Embers"), None),
            (Decimal("2650.00"), _day(1), "Electronics & headphones impulse buy (Demo)", "Shopping", None, None),
            (Decimal("190.00"), _day(0), "Morning espresso & bagel (Demo)", "Campus Spending", _vid("Cup of Joe"), None),
        ]
        for amt, dt, desc, cat_name, vid, tid in sample_rows:
            db.add(
                Expense(
                    user_id=user.id,
                    amount=amt,
                    spent_on=dt,
                    description=desc,
                    category_id=cats.get(cat_name).id if cat_name in cats else None,
                    vendor_id=vid,
                    trip_id=tid,
                )
            )
            created_expenses += 1

    group = db.scalar(
        select(Group).where(Group.created_by == user.id, Group.name == "Hostel Block B Crew (Demo)")
    )
    if not group:
        friends = []
        for email, name in [
            ("rohan.demo@woxsen.edu.in", "Rohan Verma (Demo)"),
            ("ananya.demo@woxsen.edu.in", "Ananya Rao (Demo)"),
        ]:
            f = db.scalar(select(User).where(User.email == email))
            if not f:
                f = User(email=email, full_name=name, hashed_password=hash_password("DemoPass123"))
                db.add(f)
                db.flush()
            friends.append(f)

        group = Group(name="Hostel Block B Crew (Demo)", created_by=user.id)
        db.add(group)
        db.flush()
        db.add(GroupMember(group_id=group.id, user_id=user.id, role="admin"))
        for f in friends:
            db.add(GroupMember(group_id=group.id, user_id=f.id, role="member"))
        db.flush()

        ge = Expense(
            user_id=user.id,
            group_id=group.id,
            category_id=cats.get("Food & Dining").id if "Food & Dining" in cats else None,
            amount=Decimal("900.00"),
            spent_on=today - timedelta(days=2),
            description="Pizza night order (Demo)",
        )
        db.add(ge)
        db.flush()
        db.add(ExpenseSplit(expense_id=ge.id, user_id=user.id, share_amount=Decimal("300.00"), is_settled=True))
        for f in friends:
            db.add(ExpenseSplit(expense_id=ge.id, user_id=f.id, share_amount=Decimal("300.00"), is_settled=False))

    db.commit()
    return {"status": "seeded", "expenses_created": created_expenses}
