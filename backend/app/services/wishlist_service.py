"""Wishlist business logic. All operations are scoped to a single user."""

from datetime import datetime, timezone

from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.schemas.wishlist import WishlistAdd, WishlistItem


class WishlistService:
    def __init__(self, db: AsyncDatabase):
        self._db = db

    async def list_items(self, user_id: str) -> list[WishlistItem]:
        cursor = self._db["wishlists"].find({"user_id": user_id}).sort(
            "added_at", -1
        )
        docs = await cursor.to_list(length=500)

        matched = await self._matched_skin_uuids(user_id)
        return [
            WishlistItem(
                skin_uuid=d["skin_uuid"],
                skin_name=d.get("skin_name"),
                display_icon=d.get("display_icon"),
                content_tier=d.get("content_tier"),
                added_at=d["added_at"],
                matched_in_entries=d["skin_uuid"] in matched,
            )
            for d in docs
        ]

    async def _matched_skin_uuids(self, user_id: str) -> set[str]:
        cursor = self._db["store_entries"].find(
            {"user_id": user_id}, {"skin_uuid": 1}
        )
        docs = await cursor.to_list(length=1000)
        return {d["skin_uuid"] for d in docs}

    async def add(self, user_id: str, body: WishlistAdd) -> WishlistItem:
        doc = {
            "user_id": user_id,
            "skin_uuid": body.skin_uuid,
            "skin_name": body.skin_name,
            "display_icon": body.display_icon,
            "content_tier": body.content_tier,
            "added_at": datetime.now(timezone.utc),
        }
        try:
            result = await self._db["wishlists"].insert_one(doc)
        except DuplicateKeyError:
            raise HTTPException(status_code=409, detail="Skin already in wishlist")
        doc["_id"] = result.inserted_id
        return WishlistItem(
            skin_uuid=doc["skin_uuid"],
            skin_name=doc.get("skin_name"),
            display_icon=doc.get("display_icon"),
            content_tier=doc.get("content_tier"),
            added_at=doc["added_at"],
        )

    async def remove(self, user_id: str, skin_uuid: str) -> None:
        result = await self._db["wishlists"].delete_one(
            {"user_id": user_id, "skin_uuid": skin_uuid}
        )
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Skin not in wishlist")
