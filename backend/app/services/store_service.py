"""Business logic for store offers, history, and manual entries."""

from datetime import datetime, timezone

from bson import ObjectId
from fastapi import HTTPException
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.schemas.store import StoreEntryCreate, StoreEntryOut, StoreOffer, StoreResponse
from app.services.store_provider import StoreProvider, get_store_provider


def _entry_out(doc: dict) -> StoreEntryOut:
    return StoreEntryOut(
        id=str(doc["_id"]),
        skin_uuid=doc["skin_uuid"],
        skin_name=doc.get("skin_name"),
        weapon_name=doc.get("weapon_name"),
        display_icon=doc.get("display_icon"),
        content_tier=doc.get("content_tier"),
        original_price=float(doc.get("original_price", 0)),
        discounted_price=float(doc.get("discounted_price", 0)),
        discount_percentage=int(doc.get("discount_percentage", 0)),
        currency=doc.get("currency", "VP"),
        expiration_time=doc["expiration_time"],
        source=doc.get("source", "manual"),
        note=doc.get("note"),
        created_at=doc["created_at"],
    )


class StoreService:
    def __init__(self, db: AsyncDatabase, provider: StoreProvider):
        self._db = db
        self._provider = provider

    @classmethod
    def for_db(cls, db: AsyncDatabase) -> "StoreService":
        return cls(db, get_store_provider(db))

    async def _record_fetch(self, user_id: str, kind: str, offers: list[StoreOffer]):
        now = datetime.now(timezone.utc)
        rotation = now.strftime("%Y-%m-%d") if kind != "night_market" else now.strftime("%Y-W%W")
        await self._db["store_history"].update_one(
            {"user_id": user_id, "kind": kind, "rotation": rotation},
            {
                "$set": {
                    "user_id": user_id,
                    "kind": kind,
                    "rotation": rotation,
                    "provider": self._provider.name,
                    "offer_count": len(offers),
                    "fetched_at": now,
                }
            },
            upsert=True,
        )

    def _response(self, kind: str, offers: list[StoreOffer]) -> StoreResponse:
        return StoreResponse(
            kind=kind,
            provider=self._provider.name,
            is_mock_data=self._provider.is_mock,
            offers=offers,
        )

    async def daily_store(self, user_id: str) -> StoreResponse:
        offers = await self._provider.get_daily_store(user_id)
        await self._record_fetch(user_id, "daily", offers)
        return self._response("daily", offers)

    async def night_market(self, user_id: str) -> StoreResponse:
        offers = await self._provider.get_night_market(user_id)
        await self._record_fetch(user_id, "night_market", offers)
        return self._response("night_market", offers)

    async def bundles(self, user_id: str) -> StoreResponse:
        offers = await self._provider.get_featured_bundles(user_id)
        await self._record_fetch(user_id, "bundles", offers)
        return self._response("bundles", offers)

    async def wallet(self, user_id: str) -> dict:
        return await self._provider.get_wallet(user_id)

    async def inventory(self, user_id: str) -> list[dict]:
        return await self._provider.get_inventory(user_id)

    async def history(self, user_id: str) -> list[StoreEntryOut]:
        cursor = self._db["store_entries"].find({"user_id": user_id}).sort(
            "created_at", -1
        )
        docs = await cursor.to_list(length=100)
        return [_entry_out(d) for d in docs]

    async def add_entry(self, user_id: str, body: StoreEntryCreate) -> StoreEntryOut:
        original = body.original_price
        discounted = body.discounted_price
        pct = (
            round((1 - discounted / original) * 100)
            if original > 0
            else 0
        )
        now = datetime.now(timezone.utc)
        doc = {
            "user_id": user_id,
            "skin_uuid": body.skin_uuid,
            "skin_name": body.skin_name,
            "weapon_name": body.weapon_name,
            "display_icon": body.display_icon,
            "content_tier": body.content_tier,
            "original_price": original,
            "discounted_price": discounted,
            "discount_percentage": max(0, min(100, pct)),
            "currency": body.currency,
            "expiration_time": body.expiration_time or now,
            "source": "manual",
            "note": body.note,
            "created_at": now,
        }
        try:
            result = await self._db["store_entries"].insert_one(doc)
        except DuplicateKeyError:
            raise HTTPException(status_code=409, detail="Entry already exists")
        doc["_id"] = result.inserted_id
        return _entry_out(doc)

    async def delete_entry(self, user_id: str, entry_id: str) -> None:
        try:
            oid = ObjectId(entry_id)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid entry id")
        result = await self._db["store_entries"].delete_one(
            {"_id": oid, "user_id": user_id}
        )
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Entry not found")
