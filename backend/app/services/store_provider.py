"""Store data providers.

The active provider is selected with the STORE_PROVIDER env var:
  - "mock"    -> MockStoreProvider (default, development)
  - "manual"  -> ManualStoreProvider (offers entered by the user)
  - "riot"    -> RiotStoreProvider (stub for a future authorized integration)
"""

import random
from abc import ABC, abstractmethod
from datetime import datetime, timezone

from fastapi import HTTPException

from app.core.config import settings
from app.schemas.store import StoreOffer
from app.services import rotation, valorant_api

DEFAULT_TIER_PRICE_VP = 1775


def _tier_price(skin: dict) -> float:
    tier = skin.get("contentTier") or {}
    price = tier.get("estimatedPriceVp")
    return float(price) if price else float(DEFAULT_TIER_PRICE_VP)


def _tier_name(skin: dict) -> str | None:
    tier = skin.get("contentTier") or {}
    return tier.get("devName") or tier.get("displayName")


def _to_offer(
    skin: dict,
    weapon_name: str | None,
    discount_pct: int,
    expiration: datetime,
    source: str,
) -> StoreOffer:
    original = _tier_price(skin)
    discounted = round(original * (1 - discount_pct / 100), 2)
    return StoreOffer(
        skin_uuid=skin["uuid"],
        skin_name=skin.get("displayName"),
        weapon_name=weapon_name,
        display_icon=skin.get("displayIcon"),
        content_tier=_tier_name(skin),
        original_price=original,
        discounted_price=discounted,
        discount_percentage=discount_pct,
        currency="VP",
        expiration_time=expiration,
        source=source,
    )


async def _catalogue() -> tuple[list[dict], dict[str, str]]:
    """Return (skins, skin_uuid -> weapon display name) using real valorant-api.com data."""
    weapon_names: dict[str, str] = {}
    skins: list[dict] = []
    try:
        weapons = await valorant_api.get_weapons()
        for w in weapons:
            for s in w.get("skins", []):
                weapon_names[s["uuid"]] = w.get("displayName")
                skins.append(s)
    except HTTPException:
        skins = await valorant_api.get_skins()
    return skins, weapon_names


class StoreProvider(ABC):
    name: str = "base"
    is_mock: bool = False

    @abstractmethod
    async def get_daily_store(self, user_id: str | None = None) -> list[StoreOffer]: ...

    @abstractmethod
    async def get_night_market(self, user_id: str | None = None) -> list[StoreOffer]: ...

    @abstractmethod
    async def get_featured_bundles(self, user_id: str | None = None) -> list[StoreOffer]: ...

    @abstractmethod
    async def get_wallet(self, user_id: str | None = None) -> dict: ...

    @abstractmethod
    async def get_inventory(self, user_id: str | None = None) -> list[dict]: ...


class MockStoreProvider(StoreProvider):
    """Deterministic sample offers built from real skin data.

    Offers rotate daily and are clearly labelled source="mock". They are NOT
    real personalized store data.
    """

    name = "mock"
    is_mock = True

    async def _pick(
        self,
        count: int,
        seed: int,
        discount_range: tuple[int, int],
        market_type: str,
    ) -> list[StoreOffer]:
        skins, weapon_names = await _catalogue()
        usable = [s for s in skins if s.get("displayIcon") and s.get("uuid")]
        if not usable:
            raise HTTPException(status_code=502, detail="Skin catalogue unavailable")

        rng = random.Random(seed)
        chosen = rng.sample(usable, min(count, len(usable)))
        expiration = rotation.next_reset(market_type)

        offers = []
        for skin in chosen:
            lo, hi = discount_range
            pct = rng.randint(lo, hi)
            offers.append(
                _to_offer(skin, weapon_names.get(skin["uuid"]), pct, expiration, self.name)
            )
        return offers

    async def get_daily_store(self, user_id: str | None = None) -> list[StoreOffer]:
        seed = rotation.current_rotation_id("daily")
        seed = int(seed.rsplit(":", 1)[-1].replace("-", ""))
        return await self._pick(4, seed, (10, 30), "daily")

    async def get_night_market(self, user_id: str | None = None) -> list[StoreOffer]:
        seed = rotation.current_rotation_id("night_market")
        seed = int("".join(c for c in seed if c.isdigit()))
        return await self._pick(6, seed, (25, 60), "night_market")

    async def get_featured_bundles(self, user_id: str | None = None) -> list[StoreOffer]:
        seed = rotation.current_rotation_id("night_market")
        seed = int("".join(c for c in seed if c.isdigit())) + 11
        return await self._pick(3, seed, (15, 35), "night_market")

    async def get_wallet(self, user_id: str | None = None) -> dict:
        return {
            "provider": self.name,
            "vp_balance": None,
            "currency": "VP",
            "note": "Mock provider — no real wallet data.",
        }

    async def get_inventory(self, user_id: str | None = None) -> list[dict]:
        return []


class ManualStoreProvider(StoreProvider):
    """Serves offers that the user entered themselves via /store/entries."""

    name = "manual"
    is_mock = False

    def __init__(self, db):
        self._db = db

    async def _entries(self, user_id: str | None, market_type: str) -> list[dict]:
        """Active manual entries for the user's current rotation.

        Filters: user, market type, current rotation, and unexpired offers.
        """
        if not user_id:
            return []
        now = datetime.now(timezone.utc)
        cursor = self._db["store_entries"].find(
            {
                "user_id": user_id,
                "source": "manual",
                "market_type": market_type,
                "rotation_id": rotation.current_rotation_id(market_type, now),
                "expiration_time": {"$gt": now},
            }
        ).sort("created_at", 1)
        return await cursor.to_list(length=rotation.MARKET_LIMITS[market_type])

    async def get_daily_store(self, user_id: str | None = None) -> list[StoreOffer]:
        return [self._to_offer(e) for e in await self._entries(user_id, "daily")]

    async def get_night_market(self, user_id: str | None = None) -> list[StoreOffer]:
        return [
            self._to_offer(e)
            for e in await self._entries(user_id, "night_market")
        ]

    async def get_featured_bundles(self, user_id: str | None = None) -> list[StoreOffer]:
        return []

    @staticmethod
    def _to_offer(e: dict) -> StoreOffer:
        original = float(e.get("original_price", 0))
        discounted = float(e.get("discounted_price", 0))
        pct = (
            round((1 - discounted / original) * 100)
            if original > 0
            else 0
        )
        return StoreOffer(
            skin_uuid=e["skin_uuid"],
            skin_name=e.get("skin_name"),
            weapon_name=e.get("weapon_name"),
            display_icon=e.get("display_icon"),
            content_tier=e.get("content_tier"),
            original_price=original,
            discounted_price=discounted,
            discount_percentage=max(0, min(100, pct)),
            currency=e.get("currency", "VP"),
            expiration_time=e["expiration_time"],
            source="manual",
            entry_id=str(e["_id"]),
        )

    async def get_wallet(self, user_id: str | None = None) -> dict:
        return {
            "provider": self.name,
            "vp_balance": None,
            "currency": "VP",
            "note": "Manual provider — wallet data is not tracked.",
        }

    async def get_inventory(self, user_id: str | None = None) -> list[dict]:
        return []


class RiotStoreProvider(StoreProvider):
    """Placeholder for a future authorized Riot integration.

    Requires a licensed/authorized data path — never implement this with
    captured credentials, cookies, or unofficial session tokens.
    """

    name = "riot"
    is_mock = False

    def _unavailable(self):
        raise HTTPException(
            status_code=501,
            detail="Riot store provider is not implemented. It requires an "
            "authorized Riot integration.",
        )

    async def get_daily_store(self, user_id: str | None = None) -> list[StoreOffer]:
        self._unavailable()

    async def get_night_market(self, user_id: str | None = None) -> list[StoreOffer]:
        self._unavailable()

    async def get_featured_bundles(self, user_id: str | None = None) -> list[StoreOffer]:
        self._unavailable()

    async def get_wallet(self, user_id: str | None = None) -> dict:
        self._unavailable()

    async def get_inventory(self, user_id: str | None = None) -> list[dict]:
        self._unavailable()


def get_store_provider(db=None) -> StoreProvider:
    name = (settings.store_provider or "mock").lower()
    if name == "manual" and db is not None:
        return ManualStoreProvider(db)
    if name == "riot":
        return RiotStoreProvider()
    return MockStoreProvider()
