"""Business logic for store offers, history snapshots, and manual entries."""

import logging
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
from app.services.store_provider import (
    ManualStoreProvider,
    StoreProvider,
    get_store_provider,
)

# Fallback limit if a market type is missing from rotation.MARKET_LIMITS.
DEFAULT_ENTRY_LIMIT = 50

logger = logging.getLogger("valostore.store")

_MARKET_FETCHERS = {
    "daily": "get_daily_store",
    "night_market": "get_night_market",
    "bundles": "get_featured_bundles",
}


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
        version=doc.get("version", 1),
    )


def _aware(ts: datetime | None) -> datetime:
    if ts is None:
        return datetime.min.replace(tzinfo=timezone.utc)
    return ts if ts.tzinfo is not None else ts.replace(tzinfo=timezone.utc)


def _normalize_utc(ts, truncate_ms: bool = True) -> datetime | None:
    """Normalize a timestamp to aware UTC at BSON millisecond precision.

    PyMongo returns BSON datetimes as naive and truncates to milliseconds,
    so naive and aware values describing the same instant — or values that
    differ only below millisecond precision — must compare equal.
    """
    if ts is None:
        return None
    if isinstance(ts, str):
        ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if not isinstance(ts, datetime):
        return None
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    else:
        ts = ts.astimezone(timezone.utc)
    if truncate_ms:
        ts = ts.replace(microsecond=(ts.microsecond // 1000) * 1000)
    return ts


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
        provider: StoreProvider | None = None,
    ):
        """Append an immutable versioned snapshot of the offers.

        Snapshots are never updated in place: each change produces a new
        document with an incrementing `version` per
        (user, market_type, rotation_id, provider). If the newest snapshot
        already holds identical offers, nothing is written. Mock and manual
        providers stay distinguishable.
        """
        prov = provider or self._provider
        # Normalize every timestamp inside the payload and the top-level
        # expiration to UTC milliseconds so BSON round-trips compare equal.
        payload = [
            o.model_copy(
                update={"expiration_time": _normalize_utc(o.expiration_time)}
            ).model_dump(mode="json")
            for o in offers
        ]
        expiration = (
            _normalize_utc(offers[0].expiration_time) if offers else None
        )
        key = {
            "user_id": user_id,
            "market_type": market_type,
            "rotation_id": rotation_id,
            "provider": prov.name,
        }
        collection = self._db["store_history"]

        for _ in range(2):  # one retry on a concurrent version collision
            docs = await collection.find(key).to_list(length=None)
            latest = max(
                docs,
                key=lambda d: (
                    d.get("version") or 0,
                    _aware(d.get("captured_at") or d.get("fetched_at")),
                ),
                default=None,
            )
            if (
                latest is not None
                and latest.get("offers") == payload
                and _normalize_utc(latest.get("expiration_time")) == expiration
            ):
                return
            doc = {
                **key,
                "is_mock_data": prov.is_mock,
                "offers": payload,
                "captured_at": datetime.now(timezone.utc),
                "expiration_time": expiration,
                "version": (latest.get("version") or 0) + 1 if latest else 1,
            }
            try:
                await collection.insert_one(doc)
                return
            except DuplicateKeyError:
                continue  # another writer claimed this version; re-read and retry
        logger.warning(
            "Could not record store history snapshot for %s/%s",
            user_id,
            rotation_id,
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
            .sort([("captured_at", -1), ("version", -1)])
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

    @staticmethod
    def _counter_key(user_id: str, market_type: str, rotation_id: str) -> dict:
        return {
            "user_id": user_id,
            "market_type": market_type,
            "rotation_id": rotation_id,
        }

    async def _release_slot(
        self, user_id: str, market_type: str, rotation_id: str
    ) -> None:
        """Release one reserved slot, never driving the counter negative.

        The `count > 0` filter makes the decrement conditional, so repeated
        or unmatched releases are no-ops and concurrent releases cannot
        race the counter below zero.
        """
        await self._db["store_counters"].find_one_and_update(
            {**self._counter_key(user_id, market_type, rotation_id), "count": {"$gt": 0}},
            {"$inc": {"count": -1}},
        )

    async def _acquire_slot(self, user_id: str, market_type: str) -> str:
        """Atomically reserve one offer slot for the current rotation.

        Uses an atomic $inc on a per-rotation counter so concurrent requests
        cannot exceed MARKET_LIMITS. Rolls back the increment on overflow.
        """
        limit = rotation.MARKET_LIMITS.get(market_type, DEFAULT_ENTRY_LIMIT)
        rotation_id = rotation.current_rotation_id(market_type)
        key = self._counter_key(user_id, market_type, rotation_id)
        result = await self._db["store_counters"].find_one_and_update(
            key,
            {"$inc": {"count": 1}, "$setOnInsert": {**key}},
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )
        count = (result or {}).get("count", 1)
        if count > limit:
            await self._release_slot(user_id, market_type, rotation_id)
            raise HTTPException(
                status_code=409,
                detail=f"Maximum of {limit} {market_type.replace('_', ' ')} "
                "offers reached for this rotation",
            )
        return rotation_id

    async def _purge_expired_entries(self, user_id: str, market_type: str) -> None:
        """Delete expired entries in the current rotation and free their slots.

        Expired offers are no longer served by the provider, so they must not
        keep consuming rotation slots.
        """
        now = datetime.now(timezone.utc)
        rotation_id = rotation.current_rotation_id(market_type, now)
        cursor = self._db["store_entries"].find(
            {
                "user_id": user_id,
                "market_type": market_type,
                "rotation_id": rotation_id,
                "expiration_time": {"$lte": now},
            }
        )
        expired = await cursor.to_list(length=None)
        for entry in expired:
            result = await self._db["store_entries"].delete_one(
                {"_id": entry["_id"], "user_id": user_id}
            )
            if result.deleted_count:
                await self._release_slot(user_id, market_type, rotation_id)

    async def _snapshot_market(self, user_id: str, market_type: str) -> None:
        """Record a history snapshot after a successful entry mutation.

        Manual entries are always snapshotted through ManualStoreProvider so
        their history is captured even when STORE_PROVIDER=mock serves the
        public store endpoints. The snapshot is attributed to provider
        "manual", keeping it distinguishable from mock history.
        """
        if market_type in ("daily", "night_market"):
            provider = ManualStoreProvider(self._db)
        else:
            provider = self._provider
        method = getattr(provider, _MARKET_FETCHERS.get(market_type, ""), None)
        if method is None:
            return
        try:
            offers = await method(user_id)
        except Exception:
            logger.warning(
                "Post-write snapshot fetch failed for %s/%s",
                user_id,
                market_type,
                exc_info=True,
            )
            return
        await self._record_fetch(
            user_id,
            market_type,
            rotation.current_rotation_id(market_type),
            offers,
            provider=provider,
        )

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

        await self._purge_expired_entries(user_id, body.market_type)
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
            await self._release_slot(user_id, body.market_type, rotation_id)
            raise HTTPException(status_code=409, detail="Entry already exists")
        except Exception:
            await self._release_slot(user_id, body.market_type, rotation_id)
            raise
        doc["_id"] = result.inserted_id
        await self._snapshot_market(user_id, body.market_type)
        return _entry_out(doc)

    async def delete_entry(self, user_id: str, entry_id: str) -> None:
        try:
            oid = ObjectId(entry_id)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid entry id")
        entry = await self._db["store_entries"].find_one(
            {"_id": oid, "user_id": user_id}
        )
        if entry is None:
            raise HTTPException(status_code=404, detail="Entry not found")
        result = await self._db["store_entries"].delete_one(
            {"_id": oid, "user_id": user_id}
        )
        if result.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Entry not found")
        # Release the reserved slot exactly once — a repeated delete finds no
        # document and returns 404 before reaching this point.
        if entry.get("rotation_id"):
            await self._release_slot(
                user_id, entry.get("market_type") or "daily", entry["rotation_id"]
            )
        await self._snapshot_market(user_id, entry.get("market_type") or "daily")
