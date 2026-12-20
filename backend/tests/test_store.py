"""Unit tests for store providers and services (no database required)."""

import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

from app.schemas.store import StoreEntryCreate, StoreOffer
from app.services import rotation, store_provider, valorant_api
from app.services.store_provider import (
    ManualStoreProvider,
    MockStoreProvider,
    RiotStoreProvider,
    get_store_provider,
)
from tests.fakes import FakeDB


def run(coro):
    return asyncio.run(coro)


def make_entry(
    user_id="u1",
    skin_uuid="skin-1",
    market_type="daily",
    rotation_id=None,
    expiration_time=None,
    **extra,
):
    return {
        "_id": extra.pop("_id", "e1"),
        "user_id": user_id,
        "skin_uuid": skin_uuid,
        "skin_name": "Manual Skin",
        "original_price": 1775,
        "discounted_price": 1000,
        "currency": "VP",
        "market_type": market_type,
        "rotation_id": rotation_id or rotation.current_rotation_id(market_type),
        "expiration_time": expiration_time or rotation.next_reset(market_type),
        "source": "manual",
        "created_at": datetime.now(timezone.utc),
        **extra,
    }


def _fake_weapons():
    skins = []
    for i in range(20):
        skins.append(
            {
                "uuid": f"skin-{i}",
                "displayName": f"Test Skin {i}",
                "contentTierUuid": f"tier-{i % 3}",
                "contentTier": {
                    "devName": ["select", "deluxe", "premium"][i % 3],
                    "displayName": ["Select", "Deluxe", "Premium"][i % 3],
                    "estimatedPriceVp": [875, 1275, 1775][i % 3],
                },
                "displayIcon": f"https://example.com/icon-{i}.png",
            }
        )
    return [
        {"uuid": "w1", "displayName": "Vandal", "skins": skins[:10]},
        {"uuid": "w2", "displayName": "Phantom", "skins": skins[10:]},
    ]


@pytest.fixture(autouse=True)
def fake_catalogue(monkeypatch):
    async def _weapons():
        return _fake_weapons()

    monkeypatch.setattr(valorant_api, "get_weapons", _weapons)


class TestMockStoreProvider:
    def test_daily_store_has_four_offers(self):
        offers = run(MockStoreProvider().get_daily_store("user-1"))
        assert len(offers) == 4

    def test_night_market_has_six_offers(self):
        offers = run(MockStoreProvider().get_night_market("user-1"))
        assert len(offers) == 6

    def test_offer_fields_and_pricing(self):
        offers = run(MockStoreProvider().get_daily_store("user-1"))
        for o in offers:
            assert o.skin_uuid
            assert o.skin_name
            assert o.weapon_name in {"Vandal", "Phantom"}
            assert o.display_icon
            assert o.content_tier
            assert o.original_price > 0
            assert 0 <= o.discounted_price < o.original_price
            assert o.discount_percentage > 0
            assert o.currency == "VP"
            assert o.expiration_time > datetime.now(timezone.utc)
            assert o.source == "mock"

    def test_expiration_matches_configured_reset(self):
        offers = run(MockStoreProvider().get_daily_store("u"))
        expected = rotation.next_reset("daily")
        for o in offers:
            assert o.expiration_time == expected

    def test_deterministic_within_rotation(self):
        p = MockStoreProvider()
        a = run(p.get_daily_store("u"))
        b = run(p.get_daily_store("u"))
        assert [o.skin_uuid for o in a] == [o.skin_uuid for o in b]

    def test_wallet_has_no_fabricated_balance(self):
        wallet = run(MockStoreProvider().get_wallet("u"))
        assert wallet["vp_balance"] is None
        assert wallet["provider"] == "mock"

    def test_bundles_returns_offers(self):
        offers = run(MockStoreProvider().get_featured_bundles("u"))
        assert len(offers) >= 1
        assert all(isinstance(o, StoreOffer) for o in offers)


class TestManualStoreProvider:
    def test_daily_store_maps_entries(self):
        db = FakeDB()
        db["store_entries"].docs.append(make_entry())
        provider = ManualStoreProvider(db)
        offers = run(provider.get_daily_store("u1"))
        assert len(offers) == 1
        o = offers[0]
        assert o.skin_uuid == "skin-1"
        assert o.discount_percentage == pytest.approx(44, abs=1)
        assert o.source == "manual"
        assert o.entry_id is not None

    def test_night_market_entries(self):
        db = FakeDB()
        db["store_entries"].docs.append(make_entry(market_type="night_market"))
        provider = ManualStoreProvider(db)
        offers = run(provider.get_night_market("u1"))
        assert len(offers) == 1
        assert run(provider.get_daily_store("u1")) == []

    def test_other_user_sees_nothing(self):
        db = FakeDB()
        db["store_entries"].docs.append(make_entry(user_id="u1"))
        provider = ManualStoreProvider(db)
        assert run(provider.get_daily_store("u2")) == []


class TestRiotStoreProvider:
    def test_not_implemented(self):
        with pytest.raises(HTTPException) as exc:
            run(RiotStoreProvider().get_daily_store("u"))
        assert exc.value.status_code == 501


class TestProviderFactory:
    def test_defaults_to_mock(self, monkeypatch):
        monkeypatch.setattr(store_provider.settings, "store_provider", "mock")
        assert isinstance(get_store_provider(), MockStoreProvider)

    def test_manual_requires_db(self, monkeypatch):
        monkeypatch.setattr(store_provider.settings, "store_provider", "manual")
        p = get_store_provider(FakeDB())
        assert isinstance(p, ManualStoreProvider)
        assert isinstance(get_store_provider(None), MockStoreProvider)

    def test_riot(self, monkeypatch):
        monkeypatch.setattr(store_provider.settings, "store_provider", "riot")
        assert isinstance(get_store_provider(), RiotStoreProvider)


class TestSchemas:
    def test_store_offer_requires_fields(self):
        with pytest.raises(Exception):
            StoreOffer(skin_uuid="x")  # type: ignore[call-arg]

    def test_entry_create_defaults(self):
        body = StoreEntryCreate(
            skin_uuid="s1",
            original_price=1000,
            discounted_price=700,
        )
        assert body.currency == "VP"
        assert body.expiration_time is None
        assert body.market_type == "daily"
