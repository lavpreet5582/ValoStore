from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user_id
from app.core.database import get_db
from app.schemas.wishlist import UserSettings, UserSettingsUpdate

router = APIRouter()


@router.get("", response_model=UserSettings)
async def get_settings(
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    doc = await db["user_settings"].find_one({"user_id": user_id})
    if not doc:
        return UserSettings()
    return UserSettings(
        vp_packs=[
            {"vp_amount": p["vp_amount"], "inr_price": p["inr_price"]}
            for p in doc.get("vp_packs", [])
        ],
        currency=doc.get("currency", "INR"),
        updated_at=doc.get("updated_at"),
    )


@router.put("", response_model=UserSettings)
async def update_settings(
    body: UserSettingsUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    if "vp_packs" in updates:
        updates["vp_packs"] = [p.model_dump() for p in body.vp_packs or []]
    now = datetime.now(timezone.utc)
    await db["user_settings"].update_one(
        {"user_id": user_id},
        {"$set": {**updates, "updated_at": now}, "$setOnInsert": {"user_id": user_id}},
        upsert=True,
    )
    return await get_settings(user_id, db)
