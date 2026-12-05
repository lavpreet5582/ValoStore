from datetime import datetime, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.asynchronous.database import AsyncDatabase

from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.schemas.auth import AuthResponse, LoginIn, RegisterIn, UserOut

router = APIRouter()
bearer = HTTPBearer(auto_error=False)


def _user_out(doc: dict) -> UserOut:
    return UserOut(id=str(doc["_id"]), email=doc["email"])


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterIn, db: AsyncDatabase = Depends(get_db)):
    if await db["users"].find_one({"email": body.email}):
        raise HTTPException(status_code=409, detail="Email already registered")

    result = await db["users"].insert_one(
        {
            "email": body.email,
            "password_hash": hash_password(body.password),
            "created_at": datetime.now(timezone.utc),
        }
    )
    user = await db["users"].find_one({"_id": result.inserted_id})
    return AuthResponse(
        access_token=create_access_token(str(result.inserted_id)),
        user=_user_out(user),
    )


@router.post("/login", response_model=AuthResponse)
async def login(body: LoginIn, db: AsyncDatabase = Depends(get_db)):
    user = await db["users"].find_one({"email": body.email})
    if not user or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    return AuthResponse(
        access_token=create_access_token(str(user["_id"])),
        user=_user_out(user),
    )


@router.get("/me", response_model=UserOut)
async def me(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncDatabase = Depends(get_db),
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    from app.core.config import settings

    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    from bson import ObjectId

    try:
        user = await db["users"].find_one({"_id": ObjectId(payload["sub"])})
    except Exception:
        user = None
    if not user:
        raise HTTPException(status_code=401, detail="Invalid token")
    return _user_out(user)
