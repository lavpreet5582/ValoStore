"""Riot Games API client for VALORANT.

Official endpoints (https://developer.riotgames.com/docs/valorant):

- ACCOUNT-V1      https://{platform}.api.riotgames.com/riot/account/v1/accounts/...
- VAL-CONTENT-V1  GET /val/content/v1/contents          (platform host)
- VAL-MATCH-V1    /val/match/v1/matchlists/by-puuid/... (region host)
                  /val/match/v1/matches/{matchId}
- VAL-STATUS-V1   GET /val/status/v1/platform-data      (region host)

Riot Sign-On (RSO) is intentionally NOT implemented: it requires an
approved production-level API key and an explicit player consent flow.
"""

import time
from urllib.parse import quote

import httpx
from fastapi import HTTPException

from app.core.config import settings

# ACCOUNT-V1 and VAL-CONTENT-V1 are routed by Riot platform
# (americas/asia/europe/...); VAL-MATCH-V1 and VAL-STATUS-V1 by the
# VALORANT regional routing value (ap/na/eu/kr/latam/br).
PLATFORM_BASE = "https://{platform}.api.riotgames.com"
REGION_BASE = "https://{region}.api.riotgames.com"

_client = httpx.AsyncClient(timeout=15.0)


def _platform_url(path: str) -> str:
    return PLATFORM_BASE.format(platform=settings.riot_platform) + path


def _region_url(path: str) -> str:
    return REGION_BASE.format(region=settings.valorant_region) + path


def _headers() -> dict[str, str]:
    return {"X-Riot-Token": settings.riot_api_key}


def _sanitize(text: object) -> str:
    """Scrub the API key and truncate arbitrary error text."""
    msg = str(text)
    if settings.riot_api_key:
        msg = msg.replace(settings.riot_api_key, "***")
    return msg[:200]


async def _request(url: str, params: dict | None = None) -> httpx.Response:
    if not settings.riot_api_key:
        raise HTTPException(status_code=503, detail="RIOT_API_KEY is not configured")
    return await _client.get(url, headers=_headers(), params=params)


async def _get_json(url: str, params: dict | None = None):
    resp = await _request(url, params=params)
    _raise_for_status(resp)
    return resp.json()


def _raise_for_status(resp: httpx.Response) -> None:
    code = resp.status_code
    if code == 401:
        raise HTTPException(status_code=401, detail="Riot API key is invalid or expired")
    if code == 403:
        raise HTTPException(
            status_code=403,
            detail="API key is not authorized for this Riot endpoint",
        )
    if code == 404:
        raise HTTPException(status_code=404, detail="Player or resource not found")
    if code == 429:
        raise HTTPException(status_code=429, detail="Riot API rate limit exceeded")
    if code >= 500:
        raise HTTPException(status_code=502, detail="Riot API upstream error")
    resp.raise_for_status()


# ---------------------------------------------------------------- ACCOUNT-V1


async def get_puuid(game_name: str, tag_line: str) -> str:
    url = _platform_url(
        "/riot/account/v1/accounts/by-riot-id/"
        f"{quote(game_name)}/{quote(tag_line)}"
    )
    data = await _get_json(url)
    return data["puuid"]


async def get_player_summary(game_name: str, tag_line: str) -> dict:
    puuid = await get_puuid(game_name, tag_line)

    account = await _get_json(
        _platform_url(f"/riot/account/v1/accounts/by-puuid/{puuid}")
    )

    return {
        "gameName": account.get("gameName"),
        "tagLine": account.get("tagLine"),
        "puuid": puuid,
    }


# ---------------------------------------------------------------- VAL-MATCH-V1


async def get_recent_matches(game_name: str, tag_line: str, count: int = 5) -> dict:
    puuid = await get_puuid(game_name, tag_line)
    base = _region_url("/val/match/v1")

    matchlist = await _get_json(f"{base}/matchlists/by-puuid/{puuid}")
    entries = matchlist.get("history", [])[:count]

    matches = []
    for entry in entries:
        match_id = entry.get("matchId")
        if not match_id:
            continue
        match = await _get_json(f"{base}/matches/{match_id}")
        info = match.get("matchInfo", {})
        player = next(
            (p for p in match.get("players", []) if p.get("puuid") == puuid),
            None,
        )
        team = (
            next(
                (
                    t
                    for t in match.get("teams", [])
                    if player and t.get("teamID") == player.get("teamID")
                ),
                None,
            )
            if player
            else None
        )
        stats = (player or {}).get("stats", {})
        matches.append(
            {
                "matchId": match_id,
                "mapId": info.get("mapId"),
                "gameMode": info.get("gameMode"),
                "queueId": info.get("queueId"),
                "gameStartMillis": info.get("gameStartMillis"),
                "agent": player.get("characterId") if player else None,
                "kills": stats.get("kills"),
                "deaths": stats.get("deaths"),
                "assists": stats.get("assists"),
                "score": stats.get("score"),
                "won": bool(team and team.get("won")),
            }
        )

    return {"puuid": puuid, "matches": matches}


# ---------------------------------------------------------------- VAL-CONTENT-V1


async def get_content() -> dict:
    """Fetch the consolidated VAL-CONTENT-V1 catalog (English locale)."""
    return await _get_json(
        _platform_url("/val/content/v1/contents"), params={"locale": "en-US"}
    )


async def get_skins() -> list[dict]:
    content = await get_content()
    return [
        {
            "uuid": s.get("id"),
            "displayName": (s.get("localizedNames") or {}).get("en-US")
            or s.get("name"),
            "name": s.get("name"),
            "assetName": s.get("assetName"),
            "assetPath": s.get("assetPath"),
        }
        for s in content.get("skins", [])
    ]


# ------------------------------------------------------------- diagnostics


async def _probe(
    service: str, endpoint: str, url: str, params: dict | None = None
) -> tuple[dict, httpx.Response | None]:
    """Probe one Riot endpoint; returns (sanitized entry, raw response)."""
    entry = {
        "service": service,
        "endpoint": endpoint,
        "http_status": None,
        "access_granted": None,
        "response_time_ms": None,
        "error": None,
    }
    if not settings.riot_api_key:
        entry["error"] = "RIOT_API_KEY is not configured"
        return entry, None

    start = time.perf_counter()
    try:
        resp = await _client.get(url, headers=_headers(), params=params)
    except httpx.TimeoutException:
        entry["response_time_ms"] = round((time.perf_counter() - start) * 1000)
        entry["error"] = "request timed out"
        return entry, None
    except httpx.HTTPError as e:
        entry["response_time_ms"] = round((time.perf_counter() - start) * 1000)
        entry["error"] = _sanitize(e)
        return entry, None

    elapsed = round((time.perf_counter() - start) * 1000)
    code = resp.status_code
    entry["http_status"] = code
    entry["response_time_ms"] = elapsed
    # 401/403 mean the key was rejected; anything else (incl. 404/429/5xx)
    # means the request was authorized and reached the service.
    entry["access_granted"] = code not in (401, 403)

    if code == 401:
        entry["error"] = "invalid or expired API key"
    elif code == 403:
        entry["error"] = "API key not authorized for this service"
    elif code == 404:
        entry["error"] = "resource not found"
    elif code == 429:
        entry["error"] = "rate limited"
    elif code >= 500:
        entry["error"] = "upstream server error"
    elif code != 200:
        entry["error"] = "unexpected response"
    return entry, resp


async def diagnose_services(riot_id: str | None = None) -> dict:
    """Per-service availability diagnostics for the configured API key.

    ACCOUNT-V1 and VAL-MATCH-V1 are only probed when a player-supplied
    ``riot_id`` is provided — match/account data requires the player's own
    identifier (consent). No hardcoded account probes are performed.
    """
    services = []
    for service, endpoint, url, params in (
        (
            "VAL-CONTENT-V1",
            "GET /val/content/v1/contents",
            _platform_url("/val/content/v1/contents"),
            {"locale": "en-US"},
        ),
        (
            "VAL-STATUS-V1",
            "GET /val/status/v1/platform-data",
            _region_url("/val/status/v1/platform-data"),
            None,
        ),
    ):
        entry, _ = await _probe(service, endpoint, url, params=params)
        services.append(entry)

    account_url = (
        _platform_url(
            "/riot/account/v1/accounts/by-riot-id/"
            f"{quote(riot_id.partition('#')[0])}/{quote(riot_id.partition('#')[2])}"
        )
        if riot_id
        else None
    )

    if account_url:
        account_entry, account_resp = await _probe(
            "ACCOUNT-V1",
            "GET /riot/account/v1/accounts/by-riot-id/{riot_id}",
            account_url,
        )
        services.append(account_entry)

        puuid = None
        if account_resp is not None and account_resp.status_code == 200:
            try:
                puuid = account_resp.json().get("puuid")
            except Exception:
                puuid = None

        if puuid:
            match_entry, _ = await _probe(
                "VAL-MATCH-V1",
                "GET /val/match/v1/matchlists/by-puuid/{puuid}",
                _region_url(f"/val/match/v1/matchlists/by-puuid/{puuid}"),
            )
            services.append(match_entry)
        else:
            services.append(
                {
                    "service": "VAL-MATCH-V1",
                    "endpoint": "GET /val/match/v1/matchlists/by-puuid/{puuid}",
                    "http_status": None,
                    "access_granted": None,
                    "response_time_ms": None,
                    "error": "skipped — no puuid (account lookup failed or consent not provided)",
                }
            )
    else:
        for service, endpoint in (
            (
                "ACCOUNT-V1",
                "GET /riot/account/v1/accounts/by-riot-id/{riot_id}",
            ),
            (
                "VAL-MATCH-V1",
                "GET /val/match/v1/matchlists/by-puuid/{puuid}",
            ),
        ):
            services.append(
                {
                    "service": service,
                    "endpoint": endpoint,
                    "http_status": None,
                    "access_granted": None,
                    "response_time_ms": None,
                    "error": "skipped — requires a player-supplied riot_id (consent)",
                }
            )

    return {
        "platform": settings.riot_platform,
        "region": settings.valorant_region,
        "api_key_configured": bool(settings.riot_api_key),
        "services": services,
    }
