import time

import httpx
from fastapi import HTTPException

BASE_URL = "https://valorant-api.com/v1"
CACHE_TTL_SECONDS = 300

_client = httpx.AsyncClient(timeout=15.0)
_cache: dict = {"fetched_at": 0.0, "data": None}
_tiers_cache: dict = {"fetched_at": 0.0, "data": {}}

TIER_PRICES_VP = {
    "select": 875,
    "deluxe": 1275,
    "premium": 1775,
    "exclusive": 2175,
    "ultra": 2475,
}


async def get_content_tiers() -> dict[str, dict]:
    if _tiers_cache["data"] and time.time() - _tiers_cache["fetched_at"] < CACHE_TTL_SECONDS:
        return _tiers_cache["data"]
    try:
        resp = await _client.get(f"{BASE_URL}/contenttiers")
        resp.raise_for_status()
    except httpx.HTTPError:
        return _tiers_cache["data"] or {}
    tiers = {t["uuid"]: t for t in resp.json().get("data", [])}
    _tiers_cache["fetched_at"] = time.time()
    _tiers_cache["data"] = tiers
    return tiers


def _tier_info(tier_uuid: str | None, tiers: dict[str, dict]) -> dict | None:
    tier = tiers.get(tier_uuid or "")
    if not tier:
        return None
    dev_name = (tier.get("devName") or "").lower()
    return {
        "uuid": tier["uuid"],
        "displayName": tier.get("displayName"),
        "devName": tier.get("devName"),
        "displayIcon": tier.get("displayIcon"),
        "estimatedPriceVp": TIER_PRICES_VP.get(dev_name),
    }


async def get_skins() -> list[dict]:
    if _cache["data"] is not None and time.time() - _cache["fetched_at"] < CACHE_TTL_SECONDS:
        return _cache["data"]

    try:
        resp = await _client.get(f"{BASE_URL}/weapons/skins")
        resp.raise_for_status()
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"valorant-api.com request failed: {e}")

    tiers = await get_content_tiers()
    skins = [
        {
            "uuid": s["uuid"],
            "displayName": s.get("displayName"),
            "contentTierUuid": s.get("contentTierUuid"),
            "contentTier": _tier_info(s.get("contentTierUuid"), tiers),
            "displayIcon": s.get("displayIcon"),
            "themeUuid": s.get("themeUuid"),
        }
        for s in resp.json().get("data", [])
    ]

    _cache["fetched_at"] = time.time()
    _cache["data"] = skins
    return skins


_weapons_cache: dict = {"fetched_at": 0.0, "data": None}


async def get_weapons() -> list[dict]:
    if _weapons_cache["data"] is not None and time.time() - _weapons_cache["fetched_at"] < CACHE_TTL_SECONDS:
        return _weapons_cache["data"]

    try:
        resp = await _client.get(f"{BASE_URL}/weapons")
        resp.raise_for_status()
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"valorant-api.com request failed: {e}")

    tiers = await get_content_tiers()
    weapons = [
        {
            "uuid": w["uuid"],
            "displayName": w.get("displayName"),
            "category": w.get("category"),
            "displayIcon": w.get("displayIcon"),
            "skins": [
                {
                    "uuid": s["uuid"],
                    "displayName": s.get("displayName"),
                    "contentTierUuid": s.get("contentTierUuid"),
                    "contentTier": _tier_info(s.get("contentTierUuid"), tiers),
                    "displayIcon": s.get("displayIcon"),
                    "themeUuid": s.get("themeUuid"),
                }
                for s in w.get("skins", [])
            ],
        }
        for w in resp.json().get("data", [])
    ]

    _weapons_cache["fetched_at"] = time.time()
    _weapons_cache["data"] = weapons
    return weapons


async def get_skin(skin_uuid: str) -> dict:
    try:
        resp = await _client.get(f"{BASE_URL}/weapons/skins/{skin_uuid}")
    except httpx.HTTPError as e:
        raise HTTPException(status_code=502, detail=f"valorant-api.com request failed: {e}")

    if resp.status_code == 404:
        raise HTTPException(status_code=404, detail="Skin not found")
    resp.raise_for_status()

    s = resp.json().get("data", {})
    tiers = await get_content_tiers()
    return {
        "uuid": s.get("uuid"),
        "displayName": s.get("displayName"),
        "contentTierUuid": s.get("contentTierUuid"),
        "contentTier": _tier_info(s.get("contentTierUuid"), tiers),
        "displayIcon": s.get("displayIcon"),
        "wallpaper": s.get("wallpaper"),
        "themeUuid": s.get("themeUuid"),
        "chromas": [
            {
                "uuid": c.get("uuid"),
                "displayName": c.get("displayName"),
                "swatch": c.get("swatch"),
                "fullRender": c.get("fullRender"),
                "streamedVideo": c.get("streamedVideo"),
            }
            for c in s.get("chromas", [])
        ],
        "levels": [
            {
                "uuid": l.get("uuid"),
                "displayName": l.get("displayName"),
                "displayIcon": l.get("displayIcon"),
                "streamedVideo": l.get("streamedVideo"),
            }
            for l in s.get("levels", [])
        ],
    }
