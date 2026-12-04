from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.db import db, fix, insert, utcnow
from app.deps import get_current_user
from app.exceptions import BadRequest, Conflict
from app.models import Role, User
from app.schemas import LoginIn, ProfileUpdate, RegisterIn, TokenOut, UserOut
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _bad_credentials() -> HTTPException:
    return HTTPException(status_code=401, detail="Incorrect email or password", headers={"WWW-Authenticate": "Bearer"})


def _authenticate(email: str, password: str) -> User:
    doc = db.users.find_one({"email": email.lower()})
    if not doc or not verify_password(password, doc["password_hash"]):
        raise _bad_credentials()
    user = User.from_doc(doc)
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account has been deactivated")
    return user


def _token(user: User) -> TokenOut:
    return TokenOut(access_token=create_access_token(user.id, user.role.value), user=UserOut.model_validate(user))


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def register(data: RegisterIn):
    """Public self-registration. New accounts are always `developer`; admins can create other roles."""
    email = data.email.lower()
    if db.users.find_one({"email": email}, {"_id": 1}):
        raise Conflict("An account with this email already exists")
    doc = insert("users", {"name": data.name, "email": email, "password_hash": hash_password(data.password),
                           "role": Role.developer.value, "is_active": True, "created_at": utcnow()})
    return _token(User.from_doc(doc))


@router.post("/login", response_model=TokenOut)
def login(data: LoginIn):
    return _token(_authenticate(data.email, data.password))


@router.post("/token", summary="OAuth2 form login (used by Swagger 'Authorize')")
def token_form(form: OAuth2PasswordRequestForm = Depends()):
    user = _authenticate(form.username, form.password)
    return {"access_token": create_access_token(user.id, user.role.value), "token_type": "bearer"}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.put("/me", response_model=UserOut)
def update_me(data: ProfileUpdate, user: User = Depends(get_current_user)):
    changes = {}
    if data.name:
        changes["name"] = data.name.strip()
    if data.new_password:
        if not verify_password(data.current_password or "", user.password_hash):
            raise BadRequest("Current password is incorrect")
        changes["password_hash"] = hash_password(data.new_password)
    if changes:
        db.users.update_one({"_id": user.id}, {"$set": changes})
    return UserOut.model_validate(fix(db.users.find_one({"_id": user.id})))
