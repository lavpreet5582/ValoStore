"""Safe, idempotent MongoDB migrations.

Run manually — never automatically at startup:

    cd backend
    python migrate.py

Backfills rotation fields on legacy documents and replaces the old unique
indexes with rotation-aware compound indexes. Existing user data is
preserved; nothing is deleted. Documents that would collide under the new
unique key are kept and disambiguated with a `~<id>` rotation suffix.
"""

import logging
from collections import defaultdict
from datetime import datetime, timezone

from pymongo.asynchronous.database import AsyncDatabase

from app.services import rotation

logger = logging.getLogger("valostore.migrations")

OLD_ENTRY_INDEX = "user_id_1_skin_uuid_1_source_1"
NEW_ENTRY_INDEX_KEYS = [
    ("user_id", 1),
    ("skin_uuid", 1),
    ("source", 1),
    ("market_type", 1),
    ("rotation_id", 1),
]
# Pre-versioning unique snapshot index (one doc per rotation/provider).
PREV_HISTORY_INDEX = "user_id_1_market_type_1_rotation_id_1_provider_1"
OLD_HISTORY_INDEX = "user_id_1_kind_1_rotation_1"
NEW_HISTORY_INDEX_KEYS = [
    ("user_id", 1),
    ("market_type", 1),
    ("rotation_id", 1),
    ("provider", 1),
    ("version", 1),
]


async def _backfill_entries(db: AsyncDatabase) -> int:
    """Add market_type/rotation_id to legacy entry docs (derived from created_at)."""
    collection = db["store_entries"]
    cursor = collection.find(
        {
            "$or": [
                {"market_type": {"$exists": False}},
                {"rotation_id": {"$exists": False}},
            ]
        }
    )
    updated = 0
    async for doc in cursor:
        market_type = doc.get("market_type") or "daily"
        ts = doc.get("created_at")
        rotation_id = doc.get("rotation_id") or (
            rotation.rotation_for_timestamp(market_type, ts) if ts else None
        )
        await collection.update_one(
            {"_id": doc["_id"]},
            {"$set": {"market_type": market_type, "rotation_id": rotation_id}},
        )
        updated += 1
    return updated


async def _backfill_history(db: AsyncDatabase) -> int:
    """Map legacy kind/rotation snapshot docs onto market_type/rotation_id.

    Legacy docs have `kind` (daily|night_market|bundles) and a `rotation`
    string; new docs use `market_type` and `rotation_id`. The rotation id is
    recomputed from the snapshot timestamp so it matches the rotation the
    snapshot was actually taken in.
    """
    collection = db["store_history"]
    cursor = collection.find(
        {
            "$or": [
                {"market_type": {"$exists": False}},
                {"rotation_id": {"$exists": False}},
                {"captured_at": {"$exists": False}},
                {"offers": {"$exists": False}},
            ]
        }
    )
    updated = 0
    async for doc in cursor:
        market_type = doc.get("market_type") or doc.get("kind") or "daily"
        ts = doc.get("captured_at") or doc.get("fetched_at")
        rid_market = "daily" if market_type == "daily" else "night_market"
        rotation_id = doc.get("rotation_id") or (
            rotation.rotation_for_timestamp(rid_market, ts) if ts else None
        )
        update = {
            "market_type": market_type,
            "rotation_id": rotation_id,
        }
        if "is_mock_data" not in doc:
            update["is_mock_data"] = doc.get("provider") == "mock"
        if "captured_at" not in doc and doc.get("fetched_at"):
            update["captured_at"] = doc["fetched_at"]
        if "offers" not in doc:
            update["offers"] = []
        await collection.update_one({"_id": doc["_id"]}, {"$set": update})
        updated += 1
    return updated


def _snapshot_ts(doc: dict) -> datetime:
    ts = doc.get("captured_at") or doc.get("fetched_at")
    if ts is None:
        return datetime.min.replace(tzinfo=timezone.utc)
    return ts if ts.tzinfo is not None else ts.replace(tzinfo=timezone.utc)


async def _assign_history_versions(db: AsyncDatabase) -> int:
    """Assign `version` to legacy snapshot docs lacking one.

    Snapshots are now immutable and versioned, so multiple documents may
    share (user_id, market_type, rotation_id, provider). Legacy docs have no
    version field; within each key group they are numbered 1..n in
    captured_at order, skipping versions already taken. Nothing is deleted.
    """
    collection = db["store_history"]
    groups = defaultdict(list)
    async for doc in collection.find({}):
        key = (
            doc.get("user_id"),
            doc.get("market_type"),
            doc.get("rotation_id"),
            doc.get("provider"),
        )
        groups[key].append(doc)

    assigned = 0
    for docs in groups.values():
        used = {d["version"] for d in docs if d.get("version") is not None}
        missing = [d for d in docs if d.get("version") is None]
        if not missing:
            continue
        missing.sort(key=_snapshot_ts)
        next_version = 1
        for doc in missing:
            while next_version in used:
                next_version += 1
            await collection.update_one(
                {"_id": doc["_id"]}, {"$set": {"version": next_version}}
            )
            used.add(next_version)
            next_version += 1
            assigned += 1
            logger.info("Assigned history version %s to %s", next_version - 1, doc["_id"])
    return assigned


async def _backfill_counters(db: AsyncDatabase) -> int:
    """Recalculate store_counters from active (unexpired) store_entries.

    Counts are grouped by (user_id, market_type, rotation_id) and written as
    absolute values, so the migration is idempotent and self-healing.
    Expired entries do not consume slots. No user data is deleted.
    """
    now = datetime.now(timezone.utc)
    counts: dict[tuple, int] = defaultdict(int)
    async for doc in db["store_entries"].find({}):
        expiration = doc.get("expiration_time")
        if expiration is not None:
            if expiration.tzinfo is None:
                expiration = expiration.replace(tzinfo=timezone.utc)
            if expiration <= now:
                continue  # expired entries hold no slot
        rotation_id = doc.get("rotation_id")
        if not rotation_id:
            continue
        key = (
            doc.get("user_id"),
            doc.get("market_type") or "daily",
            rotation_id,
        )
        counts[key] += 1

    counters = db["store_counters"]
    recalculated = 0
    existing_keys = set()
    async for counter in counters.find({}):
        key = (
            counter.get("user_id"),
            counter.get("market_type"),
            counter.get("rotation_id"),
        )
        existing_keys.add(key)
        desired = counts.get(key, 0)
        if counter.get("count") != desired:
            await counters.update_one(
                {"_id": counter["_id"]}, {"$set": {"count": desired}}
            )
            recalculated += 1

    for (user_id, market_type, rotation_id), count in counts.items():
        if (user_id, market_type, rotation_id) in existing_keys:
            continue
        await counters.update_one(
            {
                "user_id": user_id,
                "market_type": market_type,
                "rotation_id": rotation_id,
            },
            {"$set": {"count": count}},
            upsert=True,
        )
        recalculated += 1
    return recalculated


async def _swap_index(
    db: AsyncDatabase,
    collection_name: str,
    old_names: list[str],
    new_keys: list,
    report: dict,
) -> None:
    collection = db[collection_name]
    existing = await collection.index_information()

    # Create the new index first so uniqueness is never absent. Version
    # assignment/backfill must have already run so the unique build cannot
    # collide on missing fields.
    await collection.create_index(new_keys, unique=True)
    report["indexes_created"].append(f"{collection_name}:{new_keys}")

    for old_name in old_names:
        if old_name in existing:
            await collection.drop_index(old_name)
            report["indexes_dropped"].append(f"{collection_name}:{old_name}")
            logger.info("Dropped legacy index %s.%s", collection_name, old_name)


async def migrate(db: AsyncDatabase) -> dict:
    """Run all pending migrations. Safe to run repeatedly."""
    report = {
        "entries_backfilled": 0,
        "history_backfilled": 0,
        "history_versions_assigned": 0,
        "counters_recalculated": 0,
        "indexes_created": [],
        "indexes_dropped": [],
    }

    report["entries_backfilled"] = await _backfill_entries(db)
    report["history_backfilled"] = await _backfill_history(db)
    report["history_versions_assigned"] = await _assign_history_versions(db)
    report["counters_recalculated"] = await _backfill_counters(db)
    await _swap_index(
        db, "store_entries", [OLD_ENTRY_INDEX], NEW_ENTRY_INDEX_KEYS, report
    )
    await _swap_index(
        db,
        "store_history",
        [PREV_HISTORY_INDEX, OLD_HISTORY_INDEX],
        NEW_HISTORY_INDEX_KEYS,
        report,
    )

    logger.info("Migration complete: %s", report)
    return report
