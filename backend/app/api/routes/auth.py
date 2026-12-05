from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.permissions import modules_for
from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.phone == body.phone).first()
    # Same message for unknown phone and wrong password, so it doesn't reveal which phones exist.
    if not user or not user.active or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect phone or password")
    return TokenResponse(access_token=create_access_token(str(user.id)), role=user.role, name=user.name, modules=modules_for(user.role))


@router.post("/token", response_model=TokenResponse, include_in_schema=True)
def login_form(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Form-style login so the Authorize button in /docs works (username = phone number)."""
    return login(LoginRequest(phone=form.username, password=form.password), db)


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "name": user.name, "role": user.role, "modules": modules_for(user.role)}
