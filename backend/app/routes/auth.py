from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.database.session import get_db
from app.schemas.user import Token, UserCreate, UserLogin, UserOut
from app.services.auth import DuplicateUserError, authenticate_user, register_user

router = APIRouter(prefix="/auth", tags=["auth"])

_DUPLICATE_MESSAGES = {
    "email": "An account with this email already exists",
    "student_id": "An account with this student ID already exists",
}


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    try:
        return register_user(db, payload)
    except DuplicateUserError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, _DUPLICATE_MESSAGES[exc.field]) from None


@router.post("/login", response_model=Token)
def login(payload: UserLogin, db: Session = Depends(get_db)):
    user = authenticate_user(db, payload.email, payload.password)
    if user is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token, expires_in = create_access_token(user.id)
    return Token(access_token=token, expires_in=expires_in)
