from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import hash_password
from app.database.session import get_db
from app.models import Expense, ExpenseSplit, Group, GroupMember, User
from app.schemas.finance import (
    GroupCreate,
    GroupDetailOut,
    GroupExpenseCreate,
    GroupExpenseOut,
    GroupMemberAdd,
    GroupMemberOut,
    GroupOut,
    SplitOut,
)

router = APIRouter(tags=["groups"])


def _ensure_member(db: Session, group_id: int, user_id: int) -> Group:
    group = db.get(Group, group_id)
    if not group:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Group not found")
    member = db.scalar(
        select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user_id)
    )
    if not member:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You are not a member of this group")
    return group


@router.post("/groups", response_model=GroupOut, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    group = Group(name=payload.name.strip(), created_by=user.id)
    db.add(group)
    db.flush()
    db.add(GroupMember(group_id=group.id, user_id=user.id, role="admin"))
    db.commit()
    db.refresh(group)
    return GroupOut(
        id=group.id,
        name=group.name,
        created_by=group.created_by,
        created_at=group.created_at,
        member_count=1,
        total_spent=Decimal("0.00"),
    )


@router.get("/groups", response_model=list[GroupOut])
def list_groups(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    group_ids = db.scalars(
        select(GroupMember.group_id).where(GroupMember.user_id == user.id)
    ).all()
    if not group_ids:
        return []
    groups = db.scalars(
        select(Group).where(Group.id.in_(group_ids)).order_by(Group.created_at.desc())
    ).all()
    out: list[GroupOut] = []
    for g in groups:
        total = sum((e.amount for e in g.expenses), Decimal("0.00"))
        out.append(
            GroupOut(
                id=g.id,
                name=g.name,
                created_by=g.created_by,
                created_at=g.created_at,
                member_count=len(g.members),
                total_spent=total,
            )
        )
    return out


@router.get("/groups/{group_id}", response_model=GroupDetailOut)
def get_group(
    group_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    group = _ensure_member(db, group_id, user.id)
    user_ids = {m.user_id for m in group.members}
    for e in group.expenses:
        user_ids.add(e.user_id)
        for s in e.splits:
            user_ids.add(s.user_id)
    users = {u.id: u for u in db.scalars(select(User).where(User.id.in_(user_ids))).all()}

    members_out = [
        GroupMemberOut(
            user_id=m.user_id,
            full_name=users[m.user_id].full_name,
            email=users[m.user_id].email,
            role=m.role,
        )
        for m in group.members
        if m.user_id in users
    ]
    expenses_out = [
        GroupExpenseOut(
            id=e.id,
            payer_id=e.user_id,
            payer_name=users[e.user_id].full_name if e.user_id in users else "Unknown",
            amount=e.amount,
            spent_on=e.spent_on,
            description=e.description,
            splits=[
                SplitOut(
                    id=s.id,
                    expense_id=s.expense_id,
                    user_id=s.user_id,
                    user_name=users[s.user_id].full_name if s.user_id in users else "Unknown",
                    share_amount=s.share_amount,
                    is_settled=s.is_settled,
                )
                for s in e.splits
            ],
        )
        for e in sorted(group.expenses, key=lambda x: (x.spent_on, x.id), reverse=True)
    ]
    total = sum((e.amount for e in group.expenses), Decimal("0.00"))
    return GroupDetailOut(
        id=group.id,
        name=group.name,
        created_by=group.created_by,
        created_at=group.created_at,
        member_count=len(members_out),
        total_spent=total,
        members=members_out,
        expenses=expenses_out,
    )


@router.post("/groups/{group_id}/members", response_model=GroupMemberOut, status_code=status.HTTP_201_CREATED)
def add_group_member(
    group_id: int,
    payload: GroupMemberAdd,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _ensure_member(db, group_id, user.id)
    target: User | None = None
    if payload.user_id is not None:
        target = db.get(User, payload.user_id)
    elif payload.email:
        email = payload.email.strip().lower()
        target = db.scalar(select(User).where(User.email == email))
        if not target and payload.full_name:
            # Allow quick-adding a campus friend for hackathon demo convenience
            target = User(
                email=email,
                full_name=payload.full_name.strip(),
                hashed_password=hash_password("TempFriend123"),
            )
            db.add(target)
            db.flush()
    if not target:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND,
            "User not found. Provide a registered email or include their name to add them.",
        )

    existing = db.scalar(
        select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == target.id)
    )
    if existing:
        raise HTTPException(status.HTTP_409_CONFLICT, "User is already in this group")

    db.add(GroupMember(group_id=group_id, user_id=target.id, role="member"))
    db.commit()
    return GroupMemberOut(user_id=target.id, full_name=target.full_name, email=target.email, role="member")


@router.post("/groups/{group_id}/expenses", response_model=GroupExpenseOut, status_code=status.HTTP_201_CREATED)
def add_group_expense(
    group_id: int,
    payload: GroupExpenseCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    group = _ensure_member(db, group_id, user.id)
    member_ids = {m.user_id for m in group.members}
    participant_ids = [p.user_id for p in payload.participants]
    if len(set(participant_ids)) != len(participant_ids):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Duplicate participant in split")
    if any(uid not in member_ids for uid in participant_ids):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "All split participants must be group members")

    shares: dict[int, Decimal] = {}
    total = payload.amount
    if payload.split_type == "equal":
        n = len(payload.participants)
        base = (total / Decimal(n)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        remainder = total - base * n
        for idx, p in enumerate(payload.participants):
            shares[p.user_id] = base + (remainder if idx == 0 else Decimal("0.00"))
    elif payload.split_type == "exact":
        for p in payload.participants:
            if p.value is None or p.value < 0:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "Exact split requires non-negative values")
            shares[p.user_id] = p.value.quantize(Decimal("0.01"))
        if sum(shares.values(), Decimal("0.00")) != total:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Exact split amounts must equal total expense")
    elif payload.split_type == "percent":
        pct_sum = Decimal("0")
        for p in payload.participants:
            if p.value is None or p.value < 0:
                raise HTTPException(status.HTTP_400_BAD_REQUEST, "Percent split requires non-negative values")
            pct_sum += p.value
        if abs(pct_sum - Decimal("100")) > Decimal("0.01"):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, "Percentages must add up to 100%")
        running = Decimal("0.00")
        for idx, p in enumerate(payload.participants):
            if idx == len(payload.participants) - 1:
                shares[p.user_id] = total - running
            else:
                part = (total * p.value / Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                shares[p.user_id] = part
                running += part

    exp = Expense(
        user_id=user.id,
        group_id=group_id,
        category_id=payload.category_id,
        vendor_id=payload.vendor_id,
        amount=total,
        spent_on=payload.spent_on,
        description=payload.description.strip() if payload.description else None,
    )
    db.add(exp)
    db.flush()

    for uid, amt in shares.items():
        db.add(
            ExpenseSplit(
                expense_id=exp.id,
                user_id=uid,
                share_amount=amt,
                is_settled=(uid == user.id),  # payer's own share is already settled
            )
        )
    db.commit()
    db.refresh(exp)

    users = {u.id: u for u in db.scalars(select(User).where(User.id.in_(member_ids))).all()}
    return GroupExpenseOut(
        id=exp.id,
        payer_id=exp.user_id,
        payer_name=users[exp.user_id].full_name,
        amount=exp.amount,
        spent_on=exp.spent_on,
        description=exp.description,
        splits=[
            SplitOut(
                id=s.id,
                expense_id=s.expense_id,
                user_id=s.user_id,
                user_name=users[s.user_id].full_name,
                share_amount=s.share_amount,
                is_settled=s.is_settled,
            )
            for s in exp.splits
        ],
    )


@router.get("/groups/{group_id}/balances")
def get_group_balances(
    group_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    group = _ensure_member(db, group_id, user.id)
    member_ids = [m.user_id for m in group.members]
    users = {u.id: u.full_name for u in db.scalars(select(User).where(User.id.in_(member_ids))).all()}
    net: dict[int, Decimal] = {uid: Decimal("0.00") for uid in member_ids}

    for e in group.expenses:
        for s in e.splits:
            if s.is_settled or s.user_id == e.user_id:
                continue
            net[e.user_id] = net.get(e.user_id, Decimal("0.00")) + s.share_amount
            net[s.user_id] = net.get(s.user_id, Decimal("0.00")) - s.share_amount

    # Greedy settlement simplification
    creditors = [[uid, amt] for uid, amt in net.items() if amt > 0]
    debtors = [[uid, -amt] for uid, amt in net.items() if amt < 0]
    settlements = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        pay = min(debtors[i][1], creditors[j][1])
        if pay > 0:
            settlements.append(
                {
                    "from_user_id": debtors[i][0],
                    "from_name": users.get(debtors[i][0], "Unknown"),
                    "to_user_id": creditors[j][0],
                    "to_name": users.get(creditors[j][0], "Unknown"),
                    "amount": float(pay),
                }
            )
        debtors[i][1] -= pay
        creditors[j][1] -= pay
        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1

    return {
        "balances": [
            {"user_id": uid, "full_name": users.get(uid, "Unknown"), "net_amount": float(amt)}
            for uid, amt in net.items()
        ],
        "settlements": settlements,
    }


@router.post("/splits/{split_id}/settle")
def settle_split(
    split_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    split = db.get(ExpenseSplit, split_id)
    if not split:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Split not found")
    exp = db.get(Expense, split.expense_id)
    if not exp or not exp.group_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Group expense not found")
    _ensure_member(db, exp.group_id, user.id)
    split.is_settled = True
    db.commit()
    return {"id": split.id, "is_settled": True}
