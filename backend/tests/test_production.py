"""Production-readiness tests: rotations, limits, history, security, migration."""

import asyncio
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.api.deps import get_current_user
from app.core.config import Settings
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
            "test-secret-key-for-unit-tests",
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
        s = Settings(jwt_secret="super-secret", debug=False)
        assert s.jwt_signing_secret == "super-secret"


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
        s = Settings(cors_origins="*", jwt_secret="x", debug=False)
        with pytest.raises(RuntimeError):
            s.validate()

    def test_validate_passes_with_explicit_origins(self):
        s = Settings(
            cors_origins="http://localhost:3000", jwt_secret="x", debug=False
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

    def test_dedupes_colliding_history_keys_without_deleting(self):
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
                    "captured_at": ts,
                }
            )
        run(migrate(db))
        docs = db["store_history"].docs
        assert len(docs) == 2  # nothing deleted
        rids = {d["rotation_id"] for d in docs}
        assert len(rids) == 2  # keys disambiguated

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
