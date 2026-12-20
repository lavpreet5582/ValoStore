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
OLD_HISTORY_INDEX = "user_id_1_kind_1_rotation_1"
NEW_HISTORY_INDEX_KEYS = [
    ("user_id", 1),
    ("market_type", 1),
    ("rotation_id", 1),
    ("provider", 1),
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


async def _dedupe_history_keys(db: AsyncDatabase) -> int:
    """Ensure (user_id, market_type, rotation_id, provider) is unique.

    If legacy snapshots collide under the new key, keep all documents but
    suffix the rotation_id of the later copies so no data is deleted.
    """
    collection = db["store_history"]
    groups = defaultdict(list)
    cursor = collection.find(
        {}, {"user_id": 1, "market_type": 1, "rotation_id": 1, "provider": 1, "captured_at": 1}
    )
    async for doc in cursor:
        key = (
            doc.get("user_id"),
            doc.get("market_type"),
            doc.get("rotation_id"),
            doc.get("provider"),
        )
        groups[key].append(doc)

    renamed = 0
    for key, docs in groups.items():
        if len(docs) <= 1:
            continue
        docs.sort(key=lambda d: d.get("captured_at") or d.get("fetched_at") or "")
        for extra in docs[1:]:
            new_rid = f"{extra.get('rotation_id')}~{str(extra['_id'])[-6:]}"
            await collection.update_one(
                {"_id": extra["_id"]}, {"$set": {"rotation_id": new_rid}}
            )
            renamed += 1
            logger.info("Disambiguated duplicate history snapshot %s", extra["_id"])
    return renamed


async def _swap_index(
    db: AsyncDatabase,
    collection_name: str,
    old_name: str,
    new_keys: list,
    report: dict,
) -> None:
    collection = db[collection_name]
    existing = await collection.index_information()

    # Create the new index first so uniqueness is never absent.
    await collection.create_index(new_keys, unique=True)
    report["indexes_created"].append(f"{collection_name}:{new_keys}")

    if old_name in existing:
        await collection.drop_index(old_name)
        report["indexes_dropped"].append(f"{collection_name}:{old_name}")
        logger.info("Dropped legacy index %s.%s", collection_name, old_name)


async def migrate(db: AsyncDatabase) -> dict:
    """Run all pending migrations. Safe to run repeatedly."""
    report = {
        "entries_backfilled": 0,
        "history_backfilled": 0,
        "history_deduped": 0,
        "indexes_created": [],
        "indexes_dropped": [],
    }

    report["entries_backfilled"] = await _backfill_entries(db)
    report["history_backfilled"] = await _backfill_history(db)
    report["history_deduped"] = await _dedupe_history_keys(db)
    await _swap_index(db, "store_entries", OLD_ENTRY_INDEX, NEW_ENTRY_INDEX_KEYS, report)
    await _swap_index(db, "store_history", OLD_HISTORY_INDEX, NEW_HISTORY_INDEX_KEYS, report)

    logger.info("Migration complete: %s", report)
    return report
