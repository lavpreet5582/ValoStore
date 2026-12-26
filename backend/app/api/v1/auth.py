from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.schemas.auth import DeleteAccountIn, AuthResponse, LoginIn, RegisterIn, UserOut

router = APIRouter()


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
async def me(user: dict = Depends(get_current_user)):
    return _user_out(user)


@router.delete("/me", status_code=204)
async def delete_account(
    body: DeleteAccountIn,
    user: dict = Depends(get_current_user),
    db: AsyncDatabase = Depends(get_db),
):
    if len(body.password.encode()) > 72 or not verify_password(
        body.password, user["password_hash"]
    ):
        raise HTTPException(403, "Incorrect ValoStore password")

    async def remove(session):
        result = await db["users"].delete_one(
            {"_id": user["_id"], "password_hash": user["password_hash"]},
            session=session,
        )
        if not result.deleted_count:
            raise HTTPException(409, "Account changed. Please sign in again.")
        for name in (
            "wishlists", "store_entries", "store_history", "store_counters",
            "notification_preferences", "user_settings",
        ):
            await db[name].delete_many({"user_id": str(user["_id"])}, session=session)

    # Atlas transactions roll back all deletions together on failure.
    async with db.client.start_session() as session:
        await session.with_transaction(remove)
