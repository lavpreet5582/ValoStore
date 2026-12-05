import httpx
from fastapi import HTTPException

from app.core.config import settings

ACCOUNT_BASE = "https://{platform}.api.riotgames.com"
VALORANT_BASE = "https://{region}.api.riotgames.com"

_client = httpx.AsyncClient(timeout=15.0)


def _headers() -> dict[str, str]:
    return {"X-Riot-Token": settings.riot_api_key}


async def _get(url: str, params: dict | None = None) -> dict | list:
    if not settings.riot_api_key:
        raise HTTPException(status_code=503, detail="RIOT_API_KEY is not configured")
    resp = await _client.get(url, headers=_headers(), params=params)
    if resp.status_code == 404:
        raise HTTPException(status_code=404, detail="Player not found")
    if resp.status_code == 403:
        raise HTTPException(
            status_code=403,
            detail="Riot API key does not have VALORANT access (production key required)",
        )
    if resp.status_code == 429:
        raise HTTPException(status_code=429, detail="Riot API rate limit exceeded")
    resp.raise_for_status()
    return resp.json()


async def get_puuid(game_name: str, tag_line: str) -> str:
    url = f"{ACCOUNT_BASE.format(platform=settings.riot_platform)}/riot/account/v1/accounts/by-riot-id/{game_name}/{tag_line}"
    data = await _get(url)
    return data["puuid"]


async def get_player_summary(game_name: str, tag_line: str) -> dict:
    puuid = await get_puuid(game_name, tag_line)

    url = f"{ACCOUNT_BASE.format(platform=settings.riot_platform)}/riot/account/v1/accounts/by-puuid/{puuid}"
    account = await _get(url)

    return {
        "gameName": account.get("gameName"),
        "tagLine": account.get("tagLine"),
        "puuid": puuid,
    }


async def get_recent_matches(game_name: str, tag_line: str, count: int = 5) -> dict:
    puuid = await get_puuid(game_name, tag_line)
    base = VALORANT_BASE.format(region=settings.valorant_region)

    matchlist = await _get(
        f"{base}/val/match/v2/matchlist/by-puuid/{puuid}",
        params={"start": 0, "end": count},
    )
    ids = matchlist.get("History", [])[:count]

    matches = []
    for match_id in ids:
        match = await _get(f"{base}/val/match/v2/match/{match_id}")
        meta = match.get("metadata", {})
        player = next(
            (p for p in match.get("players", []) if p.get("puuid") == puuid), None
        )
        won = False
        if player:
            team_id = player.get("teamID")
            won = any(
                t.get("teamID") == team_id and t.get("won")
                for t in match.get("teams", [])
            )
        stats = (player or {}).get("stats", {})
        matches.append(
            {
                "matchId": match_id,
                "mapId": meta.get("mapId"),
                "gameMode": meta.get("gameMode"),
                "queueId": meta.get("queueID"),
                "gameStartMillis": meta.get("gameStartMillis"),
                "agent": player.get("characterId") if player else None,
                "kills": stats.get("kills"),
                "deaths": stats.get("deaths"),
                "assists": stats.get("assists"),
                "score": stats.get("score"),
                "won": won,
            }
        )

    return {"puuid": puuid, "matches": matches}


async def check_access() -> dict:
    """Probe Riot endpoints to report what the configured key can access."""
    results: dict[str, dict] = {}

    async def probe(name: str, coro):
        try:
            await coro
            results[name] = {"status": "ok"}
        except HTTPException as e:
            results[name] = {"status": "error", "http_status": e.status_code, "detail": e.detail}
        except Exception as e:
            results[name] = {"status": "error", "detail": str(e)}

    await probe("account_lookup", get_puuid("Faker", "KO1"))

    base = VALORANT_BASE.format(region=settings.valorant_region)
    await probe("valorant_content", _get(f"{base}/val/content/v1/skins"))

    async def _matchlist_probe():
        puuid = await get_puuid("Faker", "KO1")
        await _get(f"{base}/val/match/v2/matchlist/by-puuid/{puuid}", params={"start": 0, "end": 1})

    await probe("valorant_matches", _matchlist_probe())

    return {"platform": settings.riot_platform, "region": settings.valorant_region, "endpoints": results}


async def get_skins() -> list[dict]:
    base = VALORANT_BASE.format(region=settings.valorant_region)
    skins = await _get(f"{base}/val/content/v1/skins")
    return [
        {
            "uuid": s["uuid"],
            "displayName": s.get("displayName"),
            "contentTierUuid": s.get("contentTierUuid"),
            "displayIcon": s.get("displayIcon"),
            "themeUuid": s.get("themeUuid"),
        }
        for s in skins
    ]
