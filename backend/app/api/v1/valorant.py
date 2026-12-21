from fastapi import APIRouter, HTTPException

from app.core.config import settings
from app.services import riot, valorant_api

router = APIRouter()

# Personal account/match data requires verified player consent via Riot
# Sign-On (RSO), which is not yet implemented. A manually supplied Riot ID
# is not verified consent, so these routes stay disabled until RSO ships.
_CONSENT_REQUIRED = HTTPException(
    status_code=501,
    detail="Player data endpoints require verified Riot Sign-On consent, "
    "which is not yet implemented",
)


@router.get("/player")
async def get_player():
    raise _CONSENT_REQUIRED


@router.get("/matches")
async def get_matches():
    raise _CONSENT_REQUIRED


@router.get("/status")
async def get_status():
    """Per-service Riot API availability diagnostics.

    Restricted to development mode (settings.debug). Only non-personal
    services (VAL-CONTENT-V1, VAL-STATUS-V1) are probed; account and match
    diagnostics stay disabled until verified RSO consent exists.
    """
    if not settings.debug:
        raise HTTPException(
            status_code=403,
            detail="Riot API diagnostics are restricted to development mode",
        )
    return await riot.diagnose_services()


@router.get("/weapons")
async def get_weapons():
    return await valorant_api.get_weapons()


@router.get("/skins")
async def get_skins():
    if not settings.riot_api_key:
        return await valorant_api.get_skins()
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
