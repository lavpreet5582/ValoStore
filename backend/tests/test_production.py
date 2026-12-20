"""Production-readiness tests: rotations, limits, history, security, migration."""

import asyncio
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.api.deps import get_current_user
from app.core.config import Settings, settings
from app.schemas.store import StoreEntryCreate
from app.services import rotation
from app.services.migrations import NEW_ENTRY_INDEX_KEYS, migrate
from app.services.store_provider import ManualStoreProvider
from app.services.store_service import StoreService
from tests.fakes import FakeDB
from tests.test_store import make_entry, run


def entry_body(**kw):
    base = dict(
        skin_uuid="skin-x",
        original_price=1775,
        discounted_price=1000,
    )
    base.update(kw)
    return StoreEntryCreate(**base)


def service(db):
    # Manual provider keeps tests DB-only.
    from app.services.store_provider import ManualStoreProvider as MP

    return StoreService(db, MP(db))


# ---------------------------------------------------------------- rotations
class TestRotation:
    def test_daily_reset_is_next_utc_midnight_by_default(self):
        now = datetime(2026, 12, 20, 15, 30, tzinfo=timezone.utc)
        assert rotation.next_reset("daily", now) == datetime(
            2026, 12, 21, 0, 0, tzinfo=timezone.utc
        )

    def test_daily_reset_before_boundary_rolls_to_tomorrow(self):
        now = datetime(2026, 12, 20, 0, 0, 0, 1, tzinfo=timezone.utc)
        assert rotation.next_reset("daily", now).date() == datetime(
            2026, 12, 21, tzinfo=timezone.utc
        ).date()

    def test_rotation_id_changes_across_days(self):
        day1 = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)
        day2 = datetime(2026, 12, 21, 12, 0, tzinfo=timezone.utc)
        assert rotation.current_rotation_id("daily", day1) != rotation.current_rotation_id(
            "daily", day2
        )

    def test_night_market_weekly_rotation(self):
        w1 = datetime(2026, 12, 17, 12, 0, tzinfo=timezone.utc)  # Thursday
        w2 = datetime(2026, 12, 24, 12, 0, tzinfo=timezone.utc)
        assert rotation.current_rotation_id("night_market", w1) != rotation.current_rotation_id(
            "night_market", w2
        )

    def test_all_datetimes_timezone_aware(self):
        for m in ("daily", "night_market", "bundles"):
            assert rotation.next_reset(m).tzinfo is not None
            assert rotation.current_rotation_id(m)


# ------------------------------------------------------- manual entry rules
class TestManualProviderFiltering:
    def test_expired_offers_excluded(self):
        db = FakeDB()
        db["store_entries"].docs.append(
            make_entry(expiration_time=datetime.now(timezone.utc) - timedelta(hours=1))
        )
        assert run(ManualStoreProvider(db).get_daily_store("u1")) == []

    def test_old_rotation_excluded(self):
        db = FakeDB()
        db["store_entries"].docs.append(
            make_entry(rotation_id="daily:2020-01-01")
        )
        assert run(ManualStoreProvider(db).get_daily_store("u1")) == []

    def test_same_skin_allowed_across_rotations(self):
        db = FakeDB()
        current = rotation.current_rotation_id("daily")
        for rid in (current, "daily:1999-01-01"):
            db["store_entries"].docs.append(
                make_entry(skin_uuid="same-skin", rotation_id=rid)
            )
        # Provider only shows the current rotation's entry.
        offers = run(ManualStoreProvider(db).get_daily_store("u1"))
        assert len(offers) <= 1
        assert all(o.skin_uuid == "same-skin" for o in offers)

    def test_daily_limit_is_four(self):
        db = FakeDB()
        for i in range(10):
            db["store_entries"].docs.append(make_entry(skin_uuid=f"s{i}"))
        offers = run(ManualStoreProvider(db).get_daily_store("u1"))
        assert len(offers) == 4

    def test_night_market_limit_is_six(self):
        db = FakeDB()
        for i in range(10):
            db["store_entries"].docs.append(
                make_entry(skin_uuid=f"s{i}", market_type="night_market")
            )
        offers = run(ManualStoreProvider(db).get_night_market("u1"))
        assert len(offers) == 6


# ------------------------------------------------------------- entry limits
class TestEntryLimits:
    def test_fifth_daily_entry_rejected(self):
        db = FakeDB()
        svc = service(db)
        for i in range(4):
            run(svc.add_entry("u1", entry_body(skin_uuid=f"s{i}")))
        with pytest.raises(HTTPException) as exc:
            run(svc.add_entry("u1", entry_body(skin_uuid="s5")))
        assert exc.value.status_code == 409

    def test_sixth_night_market_entry_rejected(self):
        db = FakeDB()
        svc = service(db)
        for i in range(6):
            run(
                svc.add_entry(
                    "u1", entry_body(skin_uuid=f"s{i}", market_type="night_market")
                )
            )
        with pytest.raises(HTTPException) as exc:
            run(
                svc.add_entry(
                    "u1", entry_body(skin_uuid="s7", market_type="night_market")
                )
            )
        assert exc.value.status_code == 409

    def test_limits_are_per_user(self):
        db = FakeDB()
        svc = service(db)
        for i in range(4):
            run(svc.add_entry("u1", entry_body(skin_uuid=f"s{i}")))
        # u2 has their own quota
        run(svc.add_entry("u2", entry_body(skin_uuid="other")))

    def test_concurrent_entries_cannot_exceed_limit(self):
        db = FakeDB()
        svc = service(db)

        async def add(i):
            try:
                await svc.add_entry("u1", entry_body(skin_uuid=f"s{i}"))
                return True
            except HTTPException:
                return False

        async def main():
            return await asyncio.gather(*(add(i) for i in range(7)))

        results = run(main())
        assert sum(results) == 4

    def test_expired_explicit_time_rejected(self):
        db = FakeDB()
        svc = service(db)
        past = datetime.now(timezone.utc) - timedelta(hours=1)
        with pytest.raises(HTTPException) as exc:
            run(svc.add_entry("u1", entry_body(expiration_time=past)))
        assert exc.value.status_code == 400

    def test_default_expiration_is_next_reset(self):
        db = FakeDB()
        svc = service(db)
        entry = run(svc.add_entry("u1", entry_body()))
        assert entry.expiration_time == rotation.next_reset("daily")
        assert entry.market_type == "daily"
        assert entry.rotation_id == rotation.current_rotation_id("daily")

    def test_duplicate_skin_same_rotation_rejected(self):
        db = FakeDB()

        async def setup():
            await db["store_entries"].create_index(
                [
                    ("user_id", 1),
                    ("skin_uuid", 1),
                    ("source", 1),
                    ("market_type", 1),
                    ("rotation_id", 1),
                ],
                unique=True,
            )

        run(setup())
        svc = service(db)
        run(svc.add_entry("u1", entry_body(skin_uuid="dup")))
        with pytest.raises(HTTPException) as exc:
            run(svc.add_entry("u1", entry_body(skin_uuid="dup")))
        assert exc.value.status_code == 409


# --------------------------------------------------------- history snapshots
class TestHistorySnapshots:
    def _svc_with_snapshot(self, db):
        svc = service(db)
        offers = []
        from app.schemas.store import StoreOffer

        offers.append(
            StoreOffer(
                skin_uuid="s1",
                skin_name="Skin",
                original_price=1000,
                discounted_price=700,
                discount_percentage=30,
                expiration_time=rotation.next_reset("daily"),
                source="manual",
            )
        )
        run(
            svc._record_fetch(
                "u1", "daily", rotation.current_rotation_id("daily"), offers
            )
        )
        return svc

    def test_snapshot_shape(self):
        db = FakeDB()
        svc = self._svc_with_snapshot(db)
        page = run(svc.history("u1"))
        assert page.total == 1
        snap = page.items[0]
        assert snap.market_type == "daily"
        assert snap.provider == "manual"
        assert snap.rotation_id
        assert snap.captured_at.tzinfo is not None
        assert len(snap.offers) == 1
        assert snap.offers[0].skin_uuid == "s1"

    def test_mock_and_manual_distinguishable(self):
        db = FakeDB()
        svc_manual = self._svc_with_snapshot(db)
        from app.services.store_provider import MockStoreProvider

        svc_mock = StoreService(db, MockStoreProvider())
        from app.schemas.store import StoreOffer

        offers = [
            StoreOffer(
                skin_uuid="m1",
                original_price=100,
                discounted_price=80,
                discount_percentage=20,
                expiration_time=rotation.next_reset("daily"),
                source="mock",
            )
        ]
        run(
            svc_mock._record_fetch(
                "u1", "daily", rotation.current_rotation_id("daily"), offers
            )
        )
        page = run(svc_manual.history("u1", market_type="daily"))
        providers = {s.provider for s in page.items}
        assert providers == {"manual", "mock"}
        mock_snap = next(s for s in page.items if s.provider == "mock")
        assert mock_snap.is_mock_data is True

    def test_market_type_filter(self):
        db = FakeDB()
        svc = self._svc_with_snapshot(db)
        assert run(svc.history("u1", market_type="night_market")).total == 0
        assert run(svc.history("u1", market_type="daily")).total == 1

    def test_date_filter(self):
        db = FakeDB()
        svc = self._svc_with_snapshot(db)
        future = datetime.now(timezone.utc) + timedelta(days=1)
        past = datetime.now(timezone.utc) - timedelta(days=1)
        assert run(svc.history("u1", date_from=future)).total == 0
        assert run(svc.history("u1", date_to=past)).total == 0
        assert run(svc.history("u1", date_from=past, date_to=future)).total == 1

    def test_pagination(self):
        db = FakeDB()
        svc = service(db)
        from app.schemas.store import StoreOffer

        for i in range(5):
            rid = f"daily:2026-01-0{i + 1}"
            offers = [
                StoreOffer(
                    skin_uuid=f"s{i}",
                    original_price=100,
                    discounted_price=80,
                    discount_percentage=20,
                    expiration_time=rotation.next_reset("daily"),
                    source="manual",
                )
            ]
            run(svc._record_fetch("u1", "daily", rid, offers))
        page1 = run(svc.history("u1", page=1, page_size=2))
        page3 = run(svc.history("u1", page=3, page_size=2))
        assert page1.total == 5 and len(page1.items) == 2
        assert len(page3.items) == 1

    def test_cross_user_history_isolation(self):
        db = FakeDB()
        svc = self._svc_with_snapshot(db)
        assert run(svc.history("u2")).total == 0


# ------------------------------------------------------------------- JWT
class TestJwtSecurity:
    def test_expired_token_rejected(self):
        expired = jwt.encode(
            {
                "sub": "507f1f77bcf86cd799439011",
                "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
            },
            settings.jwt_signing_secret,
            algorithm="HS256",
        )
        creds = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=expired
        )
        with pytest.raises(HTTPException) as exc:
            run(get_current_user(creds, FakeDB()))
        assert exc.value.status_code == 401

    def test_missing_secret_fails_in_production_mode(self):
        s = Settings(jwt_secret="", debug=False)
        with pytest.raises(RuntimeError):
            _ = s.jwt_signing_secret

    def test_missing_secret_allowed_in_debug(self):
        s = Settings(jwt_secret="", debug=True)
        assert s.jwt_signing_secret == "dev-secret-change-me"

    def test_configured_secret_used(self):
        s = Settings(
            jwt_secret="unit-test-signing-secret-0123456789abcdef", debug=False
        )
        assert s.jwt_signing_secret == "unit-test-signing-secret-0123456789abcdef"

    def test_placeholder_secret_rejected_in_production(self):
        for bad in ("dev-secret-change-me", "secret", "changeme", "super-secret"):
            s = Settings(jwt_secret=bad, debug=False)
            with pytest.raises(RuntimeError):
                _ = s.jwt_signing_secret

    def test_short_secret_rejected_in_production(self):
        s = Settings(jwt_secret="x" * 20, debug=False)
        with pytest.raises(RuntimeError):
            _ = s.jwt_signing_secret

    def test_low_entropy_secret_rejected_in_production(self):
        s = Settings(jwt_secret="a" * 64, debug=False)
        with pytest.raises(RuntimeError):
            _ = s.jwt_signing_secret

    def test_weak_secret_allowed_in_debug(self):
        s = Settings(jwt_secret="x", debug=True)
        assert s.jwt_signing_secret == "x"


# ------------------------------------------------------------------- CORS
class TestCorsConfig:
    def test_origin_list_parsing(self):
        s = Settings(cors_origins="http://localhost:3000, https://app.example.com ,")
        assert s.cors_origin_list == [
            "http://localhost:3000",
            "https://app.example.com",
        ]

    def test_lan_origin_supported(self):
        s = Settings(cors_origins="http://192.168.1.50:3000")
        assert "http://192.168.1.50:3000" in s.cors_origin_list

    def test_wildcard_rejected_by_validate(self):
        s = Settings(
            cors_origins="*",
            jwt_secret="unit-test-signing-secret-0123456789abcdef",
            debug=False,
        )
        with pytest.raises(RuntimeError):
            s.validate()

    def test_validate_passes_with_explicit_origins(self):
        s = Settings(
            cors_origins="http://localhost:3000",
            jwt_secret="unit-test-signing-secret-0123456789abcdef",
            debug=False,
        )
        s.validate()


# --------------------------------------------------------------- migration
class TestMigration:
    def _legacy_entry(self, **kw):
        doc = {
            "_id": kw.pop("_id", "old1"),
            "user_id": "u1",
            "skin_uuid": "skin-1",
            "source": "manual",
            "original_price": 100,
            "discounted_price": 80,
            "expiration_time": rotation.next_reset("daily"),
            "created_at": datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc),
        }
        doc.update(kw)
        return doc

    def test_backfills_rotation_fields(self):
        db = FakeDB()
        db["store_entries"].docs.append(self._legacy_entry())
        report = run(migrate(db))
        doc = db["store_entries"].docs[0]
        assert doc["market_type"] == "daily"
        assert doc["rotation_id"].startswith("daily:")
        assert report["entries_backfilled"] == 1

    def test_swaps_indexes(self):
        db = FakeDB()
        entries = db["store_entries"]
        asyncio_run_create = run(entries.create_index(
            [("user_id", 1), ("skin_uuid", 1), ("source", 1)], unique=True
        ))
        hist = db["store_history"]
        run(hist.create_index(
            [("user_id", 1), ("kind", 1), ("rotation", 1)], unique=True
        ))
        run(migrate(db))
        entry_indexes = run(entries.index_information())
        assert "user_id_1_skin_uuid_1_source_1" not in entry_indexes
        assert "user_id_1_skin_uuid_1_source_1_market_type_1_rotation_id_1" in entry_indexes
        hist_indexes = run(hist.index_information())
        assert "user_id_1_kind_1_rotation_1" not in hist_indexes
        assert any("market_type" in str(v["key"]) for v in hist_indexes.values())

    def test_backfills_legacy_history_kind_rotation(self):
        db = FakeDB()
        ts = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
        db["store_history"].docs.append(
            {
                "_id": "h1",
                "user_id": "u1",
                "kind": "night_market",
                "rotation": "2026-W50",
                "provider": "mock",
                "offer_count": 6,
                "fetched_at": ts,
            }
        )
        report = run(migrate(db))
        doc = db["store_history"].docs[0]
        assert doc["market_type"] == "night_market"
        assert doc["rotation_id"].startswith("night:")
        assert doc["is_mock_data"] is True
        assert report["history_backfilled"] == 1

    def test_assigns_versions_to_colliding_history_docs(self):
        db = FakeDB()
        ts = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
        for i in range(2):
            db["store_history"].docs.append(
                {
                    "_id": f"h{i}",
                    "user_id": "u1",
                    "market_type": "daily",
                    "rotation_id": "daily:2026-12-10",
                    "provider": "mock",
                    "captured_at": ts + timedelta(minutes=i),
                }
            )
        report = run(migrate(db))
        docs = db["store_history"].docs
        assert len(docs) == 2  # nothing deleted
        assert {d["version"] for d in docs} == {1, 2}
        # earlier capture got version 1
        assert docs[0]["version"] == 1
        assert report["history_versions_assigned"] == 2

    def test_backfills_counters_from_entries(self):
        db = FakeDB()
        rid = rotation.current_rotation_id("daily")
        future = datetime.now(timezone.utc) + timedelta(hours=1)
        past = datetime.now(timezone.utc) - timedelta(hours=1)
        # u1: 2 active + 1 expired daily entries in the current rotation.
        # Expired entries still hold reserved slots until purged/deleted,
        # so they MUST be counted — otherwise later releases double-decrement.
        for i in range(2):
            db["store_entries"].docs.append(
                make_entry(skin_uuid=f"a{i}", rotation_id=rid, expiration_time=future)
            )
        db["store_entries"].docs.append(
            make_entry(skin_uuid="gone", rotation_id=rid, expiration_time=past)
        )
        # u2: 1 active entry
        db["store_entries"].docs.append(
            make_entry(
                user_id="u2", skin_uuid="b1", rotation_id=rid, expiration_time=future
            )
        )
        # Stale counter that must be recalculated, not trusted.
        db["store_counters"].docs.append(
            {
                "_id": "c-stale",
                "user_id": "u1",
                "market_type": "daily",
                "rotation_id": rid,
                "count": 99,
            }
        )
        report = run(migrate(db))

        def counter(user_id):
            return next(
                c
                for c in db["store_counters"].docs
                if c["user_id"] == user_id and c["rotation_id"] == rid
            )

        assert counter("u1")["count"] == 3  # all reserved slots, incl. expired
        assert counter("u2")["count"] == 1  # backfilled via upsert
        assert report["counters_recalculated"] >= 2

        # Idempotent: a second run changes nothing.
        report2 = run(migrate(db))
        assert report2["counters_recalculated"] == 0
        assert counter("u1")["count"] == 3

    def test_no_double_decrement_after_migration_and_delete(self):
        """Regression: expired entry deleted after migration must release
        exactly one slot — the counter must equal remaining entry count."""
        from bson import ObjectId

        db = FakeDB()
        rid = rotation.current_rotation_id("daily")
        now = datetime.now(timezone.utc)
        expired_id = ObjectId()
        for i, exp in enumerate(
            [now + timedelta(hours=1), now + timedelta(hours=1), now - timedelta(hours=1)]
        ):
            doc = make_entry(
                skin_uuid=f"e{i}", rotation_id=rid, expiration_time=exp
            )
            if i == 2:
                doc["_id"] = expired_id
            db["store_entries"].docs.append(doc)

        run(migrate(db))
        svc = service(db)
        run(svc.delete_entry("u1", str(expired_id)))

        counter = next(c for c in db["store_counters"].docs if c["user_id"] == "u1")
        remaining = len(db["store_entries"].docs)
        assert remaining == 2
        assert counter["count"] == remaining  # not decremented twice

    def test_idempotent_second_run(self):
        db = FakeDB()
        db["store_entries"].docs.append(self._legacy_entry())
        run(migrate(db))
        report2 = run(migrate(db))
        assert report2["entries_backfilled"] == 0
        # indexes still present exactly once
        infos = run(db["store_entries"].index_information())
        assert "user_id_1_skin_uuid_1_source_1_market_type_1_rotation_id_1" in infos

    def test_new_index_includes_rotation(self):
        fields = [k for k, _ in NEW_ENTRY_INDEX_KEYS]
        assert fields == [
            "user_id",
            "skin_uuid",
            "source",
            "market_type",
            "rotation_id",
        ]


# ------------------------------------------------------- counter consistency
class TestCounterConsistency:
    def _counter(self, db, user_id="u1", market_type="daily"):
        rid = rotation.current_rotation_id(market_type)
        return next(
            (
                c
                for c in db["store_counters"].docs
                if c["user_id"] == user_id
                and c["market_type"] == market_type
                and c["rotation_id"] == rid
            ),
            None,
        )

    def test_delete_releases_slot_replacement_succeeds(self):
        """Regression: 4 daily offers, delete one, add another -> must succeed."""
        db = FakeDB()
        svc = service(db)
        created = [
            run(svc.add_entry("u1", entry_body(skin_uuid=f"s{i}"))) for i in range(4)
        ]
        run(svc.delete_entry("u1", created[0].id))
        replacement = run(svc.add_entry("u1", entry_body(skin_uuid="s-new")))
        assert replacement.skin_uuid == "s-new"
        # Slot accounting is exact: 4 active entries -> counter is 4 again.
        assert self._counter(db)["count"] == 4
        with pytest.raises(HTTPException) as exc:
            run(svc.add_entry("u1", entry_body(skin_uuid="s-extra")))
        assert exc.value.status_code == 409

    def test_expired_entries_free_their_slots(self):
        db = FakeDB()
        svc = service(db)
        for i in range(4):
            run(svc.add_entry("u1", entry_body(skin_uuid=f"s{i}")))
        # Expire one entry directly (as if its custom expiration passed).
        db["store_entries"].docs[0]["expiration_time"] = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        )
        run(svc.add_entry("u1", entry_body(skin_uuid="fresh")))
        # The expired doc was purged and the new offer fit in the rotation.
        assert len(db["store_entries"].docs) == 4
        assert all(d["skin_uuid"] != "s0" for d in db["store_entries"].docs)
        assert self._counter(db)["count"] == 4

    def test_failed_insert_rolls_back_slot_reservation(self):
        db = FakeDB()
        svc = service(db)
        coll = db["store_entries"]
        original = coll.insert_one

        async def boom(doc):
            raise RuntimeError("simulated insert failure")

        coll.insert_one = boom
        try:
            with pytest.raises(RuntimeError):
                run(svc.add_entry("u1", entry_body(skin_uuid="s0")))
        finally:
            coll.insert_one = original
        # Reservation was rolled back — the slot is free again.
        counter = self._counter(db)
        assert counter is None or counter["count"] == 0
        run(svc.add_entry("u1", entry_body(skin_uuid="s1")))
        assert self._counter(db)["count"] == 1

    def test_duplicate_insert_rolls_back_slot_reservation(self):
        db = FakeDB()

        async def setup():
            await db["store_entries"].create_index(
                [
                    ("user_id", 1),
                    ("skin_uuid", 1),
                    ("source", 1),
                    ("market_type", 1),
                    ("rotation_id", 1),
                ],
                unique=True,
            )

        run(setup())
        svc = service(db)
        run(svc.add_entry("u1", entry_body(skin_uuid="dup")))
        with pytest.raises(HTTPException) as exc:
            run(svc.add_entry("u1", entry_body(skin_uuid="dup")))
        assert exc.value.status_code == 409
        # Failed duplicate must not leak a slot.
        assert self._counter(db)["count"] == 1

    def test_repeated_delete_does_not_decrement_twice(self):
        db = FakeDB()
        svc = service(db)
        entry = run(svc.add_entry("u1", entry_body()))
        run(svc.delete_entry("u1", entry.id))
        with pytest.raises(HTTPException) as exc:
            run(svc.delete_entry("u1", entry.id))
        assert exc.value.status_code == 404
        counter = self._counter(db)
        assert counter is None or counter["count"] == 0

    def test_delete_without_counter_never_goes_negative(self):
        db = FakeDB()
        svc = service(db)
        # Entry exists but no counter doc was ever created for it.
        doc = make_entry()
        from bson import ObjectId

        doc["_id"] = ObjectId()
        db["store_entries"].docs.append(doc)
        run(svc.delete_entry("u1", str(doc["_id"])))
        counter = self._counter(db)
        assert counter is None or counter["count"] >= 0
        assert db["store_counters"].docs == [] or all(
            c["count"] >= 0 for c in db["store_counters"].docs
        )


# ---------------------------------------------------- versioned snapshots
class TestVersionedHistory:
    def _offer(self, skin_uuid, source="manual"):
        from app.schemas.store import StoreOffer

        return StoreOffer(
            skin_uuid=skin_uuid,
            original_price=1000,
            discounted_price=700,
            discount_percentage=30,
            expiration_time=rotation.next_reset("daily"),
            source=source,
        )

    def test_changed_offers_create_new_version(self):
        db = FakeDB()
        svc = service(db)
        rid = rotation.current_rotation_id("daily")
        run(svc._record_fetch("u1", "daily", rid, [self._offer("a")]))
        run(svc._record_fetch("u1", "daily", rid, [self._offer("b")]))
        page = run(svc.history("u1"))
        assert page.total == 2
        versions = sorted(s.version for s in page.items)
        assert versions == [1, 2]
        # Previous snapshot is preserved, not overwritten.
        assert {o.skin_uuid for s in page.items for o in s.offers} == {"a", "b"}

    def test_unchanged_offers_do_not_duplicate(self):
        db = FakeDB()
        svc = service(db)
        rid = rotation.current_rotation_id("daily")
        offers = [self._offer("a")]
        run(svc._record_fetch("u1", "daily", rid, offers))
        run(svc._record_fetch("u1", "daily", rid, offers))
        run(svc._record_fetch("u1", "daily", rid, list(offers)))
        assert run(svc.history("u1")).total == 1

    def test_manual_add_and_delete_capture_snapshots(self):
        db = FakeDB()
        svc = service(db)
        entry = run(svc.add_entry("u1", entry_body(skin_uuid="snap-me")))
        page = run(svc.history("u1", market_type="daily"))
        assert page.total == 1
        assert page.items[0].offers[0].skin_uuid == "snap-me"
        assert page.items[0].provider == "manual"

        run(svc.delete_entry("u1", entry.id))
        page = run(svc.history("u1", market_type="daily"))
        assert page.total == 2
        newest = page.items[0]
        assert newest.version == 2
        assert newest.offers == []

    def test_snapshot_records_required_fields(self):
        db = FakeDB()
        svc = service(db)
        rid = rotation.current_rotation_id("daily")
        run(svc._record_fetch("u1", "daily", rid, [self._offer("x")]))
        doc = db["store_history"].docs[0]
        for field in (
            "user_id",
            "rotation_id",
            "market_type",
            "provider",
            "offers",
            "captured_at",
            "expiration_time",
            "version",
        ):
            assert field in doc
        assert doc["captured_at"].tzinfo is not None

    def test_dedupe_survives_naive_bson_datetime(self):
        """Regression: PyMongo returns naive datetimes — snapshot dedupe
        must still recognize identical offers instead of duplicating."""
        db = FakeDB()
        svc = service(db)
        rid = rotation.current_rotation_id("daily")
        offer = self._offer("a")
        payload = [offer.model_dump(mode="json")]
        # Simulate a doc round-tripped through BSON: expiration_time naive.
        db["store_history"].docs.append(
            {
                "_id": "h-naive",
                "user_id": "u1",
                "market_type": "daily",
                "rotation_id": rid,
                "provider": "manual",
                "is_mock_data": False,
                "offers": payload,
                "captured_at": datetime.now(timezone.utc),
                "expiration_time": offer.expiration_time.replace(tzinfo=None),
                "version": 1,
            }
        )
        run(svc._record_fetch("u1", "daily", rid, [offer]))
        run(svc._record_fetch("u1", "daily", rid, [offer]))
        assert run(svc.history("u1")).total == 1  # no duplicates


class _StubMockProvider:
    """Minimal provider stand-in that is NOT manual-backed."""

    name = "mock"
    is_mock = True

    async def get_daily_store(self, user_id=None):
        from app.schemas.store import StoreOffer

        return [
            StoreOffer(
                skin_uuid="mock-only-skin",
                original_price=500,
                discounted_price=400,
                discount_percentage=20,
                expiration_time=rotation.next_reset("daily"),
                source="mock",
            )
        ]

    async def get_night_market(self, user_id=None):
        return []

    async def get_featured_bundles(self, user_id=None):
        return []

    async def get_wallet(self, user_id=None):
        return {}

    async def get_inventory(self, user_id=None):
        return []


class TestManualHistoryIndependentOfProvider:
    def test_add_entry_snapshots_manual_offers_in_mock_mode(self):
        """Regression: with STORE_PROVIDER=mock, manual entry mutations must
        still record manual history — not mock offers or nothing."""
        db = FakeDB()
        svc = StoreService(db, _StubMockProvider())
        entry = run(svc.add_entry("u1", entry_body(skin_uuid="manual-skin")))

        docs = [
            d
            for d in db["store_history"].docs
            if d["market_type"] == "daily"
        ]
        assert len(docs) == 1
        snap = docs[0]
        assert snap["provider"] == "manual"
        assert snap["is_mock_data"] is False
        assert snap["offers"][0]["skin_uuid"] == "manual-skin"

        run(svc.delete_entry("u1", entry.id))
        versions = sorted(d["version"] for d in db["store_history"].docs)
        assert versions == [1, 2]  # delete captured a new immutable version
        newest = max(
            db["store_history"].docs, key=lambda d: d.get("version") or 0
        )
        assert newest["offers"] == []


class TestBsonRoundTripDeduplication:
    def test_repeated_fetches_after_bson_roundtrip_make_one_snapshot(self):
        """Regression: documents decoded from BSON have naive,
        millisecond-truncated datetimes. Repeated unchanged fetches must
        still dedupe to exactly one history snapshot."""
        import bson

        db = FakeDB()
        svc = service(db)
        # Microseconds beyond BSON precision exercise ms normalization.
        exp = rotation.next_reset("daily") + timedelta(microseconds=123456)
        run(svc.add_entry("u1", entry_body(skin_uuid="rt", expiration_time=exp)))

        # Round-trip every stored doc through BSON, as PyMongo returns it.
        for name in ("store_entries", "store_history"):
            for i, doc in enumerate(db[name].docs):
                db[name].docs[i] = bson.BSON(bson.BSON.encode(doc)).decode()

        # Sanity: decoded datetimes really are naive now.
        assert db["store_entries"].docs[0]["expiration_time"].tzinfo is None

        for _ in range(3):
            run(svc.daily_store("u1"))
        assert len(db["store_history"].docs) == 1
