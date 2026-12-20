from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user_id
from app.core.database import get_db
from app.schemas.wishlist import (
    NotificationPreferences,
    NotificationPreferencesUpdate,
)

router = APIRouter()

_DEFAULTS = {
    "wishlist_alerts": True,
    "store_refresh": True,
    "night_market": True,
    "bundles": False,
}


@router.get("/preferences", response_model=NotificationPreferences)
async def get_preferences(
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    doc = await db["notification_preferences"].find_one({"user_id": user_id})
    if not doc:
        return NotificationPreferences(**_DEFAULTS)
    return NotificationPreferences(
        wishlist_alerts=doc.get("wishlist_alerts", _DEFAULTS["wishlist_alerts"]),
        store_refresh=doc.get("store_refresh", _DEFAULTS["store_refresh"]),
        night_market=doc.get("night_market", _DEFAULTS["night_market"]),
        bundles=doc.get("bundles", _DEFAULTS["bundles"]),
        updated_at=doc.get("updated_at"),
    )


@router.put("/preferences", response_model=NotificationPreferences)
async def update_preferences(
    body: NotificationPreferencesUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    updates = {k: v for k, v in body.model_dump().items() if v is not None}
    now = datetime.now(timezone.utc)
    await db["notification_preferences"].update_one(
        {"user_id": user_id},
        {"$set": {**updates, "updated_at": now}, "$setOnInsert": {"user_id": user_id}},
        upsert=True,
    )
    return await get_preferences(user_id, db)
