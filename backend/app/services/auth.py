"""Authentication business logic."""
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.models import User
from app.schemas.user import UserCreate


class DuplicateUserError(Exception):
    def __init__(self, field: str):
        self.field = field
        super().__init__(field)


def get_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def register_user(db: Session, data: UserCreate) -> User:
    """Create a user. Raises DuplicateUserError on duplicate email / student ID.

    The pre-checks give friendly errors; the unique constraints are the real
    guard, so a concurrent duplicate registration is caught via IntegrityError.
    """
    if get_user_by_email(db, data.email):
        raise DuplicateUserError("email")
    if data.student_id and db.scalar(select(User).where(User.student_id == data.student_id)):
        raise DuplicateUserError("student_id")

    user = User(
        email=data.email,
        full_name=data.full_name,
        student_id=data.student_id,
        hashed_password=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if get_user_by_email(db, data.email):
            raise DuplicateUserError("email") from None
        raise DuplicateUserError("student_id") from None
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = get_user_by_email(db, email)
    # verify_password runs a dummy hash when user is None, so timing is similar
    if verify_password(password, user.hashed_password if user else None) and user:
        return user
    return None
