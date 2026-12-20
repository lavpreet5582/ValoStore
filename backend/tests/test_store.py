"""Unit tests for store providers and services (no database required)."""

import asyncio
from datetime import datetime, timezone

import pytest
from fastapi import HTTPException

from app.schemas.store import StoreEntryCreate, StoreOffer
from app.services import store_provider, valorant_api
from app.services.store_provider import (
    ManualStoreProvider,
    MockStoreProvider,
    RiotStoreProvider,
    get_store_provider,
)


def run(coro):
    return asyncio.run(coro)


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
        {
            "uuid": "w1",
            "displayName": "Vandal",
            "skins": skins[:10],
        },
        {
            "uuid": "w2",
            "displayName": "Phantom",
            "skins": skins[10:],
        },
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

    def test_deterministic_within_day(self):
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


class _FakeCursor:
    def __init__(self, docs):
        self._docs = docs

    def sort(self, *args, **kwargs):
        return self

    async def to_list(self, length=None):
        return self._docs[:length] if length else self._docs


class _FakeCollection:
    def __init__(self, docs=None):
        self.docs = docs or []

    def find(self, query, projection=None):
        docs = []
        for d in self.docs:
            if all(d.get(k) == v for k, v in query.items()):
                docs.append(d)
        return _FakeCursor(docs)


class _FakeDB:
    def __init__(self, collections):
        self._collections = collections

    def __getitem__(self, name):
        return self._collections[name]


class TestManualStoreProvider:
    def _db(self, entries):
        return _FakeDB({"store_entries": _FakeCollection(entries)})

    def test_daily_store_maps_entries(self):
        exp = datetime(2030, 1, 1, tzinfo=timezone.utc)
        entries = [
            {
                "_id": "e1",
                "user_id": "u1",
                "skin_uuid": "skin-1",
                "skin_name": "Manual Skin",
                "original_price": 1775,
                "discounted_price": 1000,
                "currency": "VP",
                "expiration_time": exp,
                "source": "manual",
                "created_at": datetime.now(timezone.utc),
            }
        ]
        provider = ManualStoreProvider(self._db(entries))
        offers = run(provider.get_daily_store("u1"))
        assert len(offers) == 1
        o = offers[0]
        assert o.skin_uuid == "skin-1"
        assert o.discount_percentage == pytest.approx(44, abs=1)
        assert o.source == "manual"
        assert o.entry_id == "e1"

    def test_night_market_empty(self):
        provider = ManualStoreProvider(self._db([]))
        assert run(provider.get_night_market("u1")) == []

    def test_other_user_sees_nothing(self):
        exp = datetime(2030, 1, 1, tzinfo=timezone.utc)
        entries = [
            {
                "_id": "e1",
                "user_id": "u1",
                "skin_uuid": "skin-1",
                "original_price": 100,
                "discounted_price": 50,
                "expiration_time": exp,
                "source": "manual",
                "created_at": datetime.now(timezone.utc),
            }
        ]
        provider = ManualStoreProvider(self._db(entries))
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
        p = get_store_provider(_FakeDB({}))
        assert isinstance(p, ManualStoreProvider)
        # without db it falls back to mock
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
