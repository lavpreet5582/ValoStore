"""Business logic for store offers, history snapshots, and manual entries."""

from datetime import datetime, timezone

from bson import ObjectId
from fastapi import HTTPException
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.schemas.store import (
    StoreEntryCreate,
    StoreEntryOut,
    StoreHistoryPage,
    StoreHistorySnapshot,
    StoreOffer,
    StoreResponse,
)
from app.services import rotation
from app.services.store_provider import StoreProvider, get_store_provider

# Fallback limit if a market type is missing from rotation.MARKET_LIMITS.
DEFAULT_ENTRY_LIMIT = 50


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
        market_type=doc.get("market_type", "daily"),
        rotation_id=doc.get("rotation_id"),
        expiration_time=doc["expiration_time"],
        source=doc.get("source", "manual"),
        note=doc.get("note"),
        created_at=doc["created_at"],
    )


def _snapshot_out(doc: dict) -> StoreHistorySnapshot:
    return StoreHistorySnapshot(
        id=str(doc["_id"]),
        user_id=doc["user_id"],
        market_type=doc["market_type"],
        rotation_id=doc["rotation_id"],
        provider=doc["provider"],
        is_mock_data=doc.get("is_mock_data", False),
        offers=[StoreOffer(**o) for o in doc.get("offers", [])],
        captured_at=doc.get("captured_at") or doc.get("fetched_at") or doc.get("created_at"),
        expiration_time=doc.get("expiration_time"),
    )


class StoreService:
    def __init__(self, db: AsyncDatabase, provider: StoreProvider):
        self._db = db
        self._provider = provider

    @classmethod
    def for_db(cls, db: AsyncDatabase) -> "StoreService":
        return cls(db, get_store_provider(db))

    async def _record_fetch(
        self,
        user_id: str,
        market_type: str,
        rotation_id: str,
        offers: list[StoreOffer],
    ):
        """Persist an immutable-ish snapshot of the offers for this rotation.

        One document per (user, market_type, rotation_id, provider); the
        offers payload is replaced on each fetch while captured_at keeps the
        first capture time. Mock and manual providers stay distinguishable.
        """
        now = datetime.now(timezone.utc)
        expiration = offers[0].expiration_time if offers else None
        await self._db["store_history"].update_one(
            {
                "user_id": user_id,
                "market_type": market_type,
                "rotation_id": rotation_id,
                "provider": self._provider.name,
            },
            {
                "$set": {
                    "market_type": market_type,
                    "rotation_id": rotation_id,
                    "provider": self._provider.name,
                    "is_mock_data": self._provider.is_mock,
                    "offers": [o.model_dump(mode="json") for o in offers],
                    "expiration_time": expiration,
                },
                "$setOnInsert": {
                    "user_id": user_id,
                    "captured_at": now,
                },
            },
            upsert=True,
        )

    def _response(
        self, kind: str, market_type: str, offers: list[StoreOffer]
    ) -> StoreResponse:
        return StoreResponse(
            kind=kind,
            provider=self._provider.name,
            is_mock_data=self._provider.is_mock,
            rotation_id=rotation.current_rotation_id(market_type),
            offers=offers,
        )

    async def daily_store(self, user_id: str) -> StoreResponse:
        offers = await self._provider.get_daily_store(user_id)
        await self._record_fetch(
            user_id, "daily", rotation.current_rotation_id("daily"), offers
        )
        return self._response("daily", "daily", offers)

    async def night_market(self, user_id: str) -> StoreResponse:
        offers = await self._provider.get_night_market(user_id)
        await self._record_fetch(
            user_id, "night_market", rotation.current_rotation_id("night_market"), offers
        )
        return self._response("night_market", "night_market", offers)

    async def bundles(self, user_id: str) -> StoreResponse:
        offers = await self._provider.get_featured_bundles(user_id)
        await self._record_fetch(
            user_id, "bundles", rotation.current_rotation_id("night_market"), offers
        )
        return self._response("bundles", "bundles", offers)

    async def wallet(self, user_id: str) -> dict:
        return await self._provider.get_wallet(user_id)

    async def inventory(self, user_id: str) -> list[dict]:
        return await self._provider.get_inventory(user_id)

    async def history(
        self,
        user_id: str,
        market_type: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> StoreHistoryPage:
        """Paginated, filterable store offer snapshots for the user."""
        query: dict = {"user_id": user_id}
        if market_type:
            query["market_type"] = market_type
        if date_from or date_to:
            captured: dict = {}
            if date_from:
                captured["$gte"] = date_from
            if date_to:
                captured["$lte"] = date_to
            query["captured_at"] = captured

        total = await self._db["store_history"].count_documents(query)
        cursor = (
            self._db["store_history"]
            .find(query)
            .sort("captured_at", -1)
            .skip((page - 1) * page_size)
            .limit(page_size)
        )
        docs = await cursor.to_list(length=page_size)
        return StoreHistoryPage(
            items=[_snapshot_out(d) for d in docs],
            total=total,
            page=page,
            page_size=page_size,
        )

    async def _acquire_slot(self, user_id: str, market_type: str) -> None:
        """Atomically reserve one offer slot for the current rotation.

        Uses an atomic $inc on a per-rotation counter so concurrent requests
        cannot exceed MARKET_LIMITS. Rolls back the increment on overflow.
        """
        limit = rotation.MARKET_LIMITS.get(market_type, DEFAULT_ENTRY_LIMIT)
        rotation_id = rotation.current_rotation_id(market_type)
        key = {
            "user_id": user_id,
            "market_type": market_type,
            "rotation_id": rotation_id,
        }
        result = await self._db["store_counters"].find_one_and_update(
            key,
            {"$inc": {"count": 1}, "$setOnInsert": {**key}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        count = (result or {}).get("count", 1)
        if count > limit:
            await self._db["store_counters"].update_one(key, {"$inc": {"count": -1}})
            raise HTTPException(
                status_code=409,
                detail=f"Maximum of {limit} {market_type.replace('_', ' ')} "
                "offers reached for this rotation",
            )
        return rotation_id

    async def add_entry(self, user_id: str, body: StoreEntryCreate) -> StoreEntryOut:
        original = body.original_price
        discounted = body.discounted_price
        pct = (
            round((1 - discounted / original) * 100)
            if original > 0
            else 0
        )
        now = datetime.now(timezone.utc)

        expiration = body.expiration_time
        if expiration is None:
            expiration = rotation.next_reset(body.market_type, now)
        elif expiration.tzinfo is None:
            expiration = expiration.replace(tzinfo=timezone.utc)
        if expiration <= now:
            raise HTTPException(status_code=400, detail="expiration_time must be in the future")

        rotation_id = await self._acquire_slot(user_id, body.market_type)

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
            "market_type": body.market_type,
            "rotation_id": rotation_id,
            "expiration_time": expiration,
            "source": "manual",
            "note": body.note,
            "created_at": now,
        }
        try:
            result = await self._db["store_entries"].insert_one(doc)
        except DuplicateKeyError:
            await self._db["store_counters"].update_one(
                {
                    "user_id": user_id,
                    "market_type": body.market_type,
                    "rotation_id": rotation_id,
                },
                {"$inc": {"count": -1}},
            )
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
