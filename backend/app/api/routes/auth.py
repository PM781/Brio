import time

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

# Basic brute-force guard: locks a PHONE NUMBER out after too many wrong passwords, regardless of
# which IP they came from. In-memory, so it's per-process (fine for the single uvicorn worker this
# runs as; resets on restart and wouldn't be shared across workers if that ever changes) and isn't
# meant to replace a real rate limiter if this ever needs to handle serious abuse — it just closes
# the "script 10,000 passwords against one account overnight" gap before this was reachable publicly.
_MAX_ATTEMPTS = 8
_LOCKOUT_SECONDS = 15 * 60
_failed_attempts: dict[str, list[float]] = {}


def _is_locked_out(phone: str) -> bool:
    now = time.time()
    attempts = [t for t in _failed_attempts.get(phone, []) if now - t < _LOCKOUT_SECONDS]
    _failed_attempts[phone] = attempts
    return len(attempts) >= _MAX_ATTEMPTS


def _record_failure(phone: str):
    _failed_attempts.setdefault(phone, []).append(time.time())


def _clear_failures(phone: str):
    _failed_attempts.pop(phone, None)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    if _is_locked_out(body.phone):
        raise HTTPException(status_code=429, detail="Too many attempts. Try again in 15 minutes.")

    user = db.query(User).filter(User.phone == body.phone).first()
    # Same message for unknown phone and wrong password, so it doesn't reveal which phones exist.
    if not user or not user.active or not verify_password(body.password, user.password_hash):
        _record_failure(body.phone)
        raise HTTPException(status_code=401, detail="Incorrect phone or password")

    _clear_failures(body.phone)
    return TokenResponse(access_token=create_access_token(str(user.id)), role=user.role, name=user.name, modules=modules_for(user.role))


@router.post("/token", response_model=TokenResponse, include_in_schema=True)
def login_form(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Form-style login so the Authorize button in /docs works (username = phone number)."""
    return login(LoginRequest(phone=form.username, password=form.password), db)


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {"id": user.id, "name": user.name, "role": user.role, "modules": modules_for(user.role)}
