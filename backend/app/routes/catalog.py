from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database.session import get_db
from app.models import Category, User, Vendor
from app.schemas.finance import CategoryCreate, CategoryOut, VendorCreate, VendorOut, VendorUpdate

router = APIRouter(tags=["catalog"])


@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.scalars(
        select(Category)
        .where(or_(Category.user_id.is_(None), Category.user_id == user.id))
        .order_by(Category.user_id.is_not(None), Category.name)
    ).all()
    return [
        CategoryOut(id=c.id, name=c.name, icon=c.icon, is_system=c.user_id is None) for c in rows
    ]


@router.post("/categories", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    cat = Category(user_id=user.id, name=payload.name.strip(), icon=payload.icon)
    db.add(cat)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Category already exists") from None
    db.refresh(cat)
    return CategoryOut(id=cat.id, name=cat.name, icon=cat.icon, is_system=False)


@router.get("/vendors", response_model=list[VendorOut])
def list_vendors(
    vendor_type: str | None = None,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    q = select(Vendor).where(Vendor.is_active.is_(True))
    if vendor_type:
        q = q.where(Vendor.vendor_type == vendor_type)
    return db.scalars(q.order_by(Vendor.name)).all()


@router.post("/vendors", response_model=VendorOut, status_code=status.HTTP_201_CREATED)
def create_vendor(
    payload: VendorCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    vendor = Vendor(
        name=payload.name.strip(),
        vendor_type=payload.vendor_type.strip(),
        location=payload.location.strip() if payload.location else None,
    )
    db.add(vendor)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "A campus vendor with this name already exists") from None
    db.refresh(vendor)
    return vendor


@router.put("/vendors/{vendor_id}", response_model=VendorOut)
def update_vendor(
    vendor_id: int,
    payload: VendorUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    vendor = db.get(Vendor, vendor_id)
    if not vendor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vendor not found")
    if payload.name is not None:
        vendor.name = payload.name.strip()
    if payload.vendor_type is not None:
        vendor.vendor_type = payload.vendor_type.strip()
    if payload.location is not None:
        vendor.location = payload.location.strip() or None
    if payload.is_active is not None:
        vendor.is_active = payload.is_active
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Vendor name already taken") from None
    db.refresh(vendor)
    return vendor


@router.delete("/vendors/{vendor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_vendor(
    vendor_id: int,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    vendor = db.get(Vendor, vendor_id)
    if not vendor:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vendor not found")
    vendor.is_active = False
    db.commit()
