from fastapi import APIRouter, HTTPException, Query

from app.services import riot, valorant_api

router = APIRouter()


def _parse_riot_id(riot_id: str) -> tuple[str, str]:
    game_name, _, tag_line = riot_id.partition("#")
    if not game_name or not tag_line:
        raise HTTPException(status_code=400, detail="riot_id must be in name#tag format")
    return game_name, tag_line


@router.get("/player")
async def get_player(riot_id: str = Query(..., description="Riot ID, e.g. name#tag")):
    game_name, tag_line = _parse_riot_id(riot_id)
    return await riot.get_player_summary(game_name, tag_line)


@router.get("/matches")
async def get_matches(
    riot_id: str = Query(..., description="Riot ID, e.g. name#tag"),
    count: int = Query(5, ge=1, le=20),
):
    game_name, tag_line = _parse_riot_id(riot_id)
    return await riot.get_recent_matches(game_name, tag_line, count)


@router.get("/status")
async def get_status():
    return await riot.check_access()


@router.get("/weapons")
async def get_weapons():
    return await valorant_api.get_weapons()


@router.get("/skins")
async def get_skins():
    try:
        skins = await riot.get_skins()
    except HTTPException as e:
        if e.status_code != 403:
            raise
        skins = await valorant_api.get_skins()
    return skins


@router.get("/skins/{skin_uuid}")
async def get_skin(skin_uuid: str):
    return await valorant_api.get_skin(skin_uuid)
