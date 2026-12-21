"""Mocked tests for the Riot API client — no real network calls."""

import json

import httpx
import pytest
from fastapi import HTTPException

from app.api.v1 import valorant as valorant_api_router
from app.core.config import settings
from app.services import riot
from tests.test_store import run

FAKE_KEY = "RGAPI-testkey-1234567890"


def make_match(match_id: str, puuid: str = "p1", won: bool = True) -> dict:
    return {
        "matchInfo": {
            "matchId": match_id,
            "mapId": "ascent",
            "gameMode": "competitive",
            "queueId": "competitive",
            "gameStartMillis": 1700000000000,
        },
        "players": [
            {
                "puuid": puuid,
                "gameName": "Player",
                "tagLine": "TAG",
                "teamID": "Blue",
                "characterId": "agent-uuid",
                "stats": {"kills": 12, "deaths": 3, "assists": 5, "score": 250},
            }
        ],
        "teams": [{"teamID": "Blue", "won": won}],
    }


def router(handler):
    """Install a MockTransport-backed client as riot._client."""
    client = httpx.AsyncClient(
        transport=httpx.MockTransport(handler), timeout=15.0
    )
    return client


@pytest.fixture
def riot_key(monkeypatch):
    monkeypatch.setattr(settings, "riot_api_key", FAKE_KEY)
    monkeypatch.setattr(settings, "riot_platform", "asia")
    monkeypatch.setattr(settings, "valorant_region", "ap")


class TestEndpointUrls:
    def test_puuid_uses_platform_host_account_v1(self, riot_key, monkeypatch):
        urls = []

        def handler(request):
            urls.append(str(request.url))
            return httpx.Response(200, json={"puuid": "p1"})

        async def go():
            client = router(handler)
            monkeypatch.setattr(riot, "_client", client)
            try:
                return await riot.get_puuid("Some Name", "TAG")
            finally:
                await client.aclose()

        assert run(go()) == "p1"
        assert urls[0].startswith(
            "https://asia.api.riotgames.com/riot/account/v1/accounts/by-riot-id/"
        )
        assert "Some%20Name/TAG" in urls[0]

    def test_recent_matches_uses_match_v1(self, riot_key, monkeypatch):
        urls = []

        def handler(request):
            url = str(request.url)
            urls.append(url)
            if "by-riot-id" in url:
                return httpx.Response(200, json={"puuid": "p1"})
            if "matchlists/by-puuid" in url:
                return httpx.Response(
                    200,
                    json={
                        "puuid": "p1",
                        "history": [{"matchId": "m1"}, {"matchId": "m2"}],
                    },
                )
            if url.endswith("/matches/m1"):
                return httpx.Response(200, json=make_match("m1"))
            if url.endswith("/matches/m2"):
                return httpx.Response(200, json=make_match("m2", won=False))
            return httpx.Response(404)

        async def go():
            client = router(handler)
            monkeypatch.setattr(riot, "_client", client)
            try:
                return await riot.get_recent_matches("N", "T", count=2)
            finally:
                await client.aclose()

        result = run(go())
        assert result["puuid"] == "p1"
        assert len(result["matches"]) == 2
        assert result["matches"][0]["matchId"] == "m1"
        assert result["matches"][0]["kills"] == 12
        assert result["matches"][0]["won"] is True
        assert result["matches"][1]["won"] is False
        assert any("/val/match/v1/matchlists/by-puuid/p1" in u for u in urls)
        assert any("/val/match/v1/matches/m1" in u for u in urls)
        assert not any("/val/match/v2/" in u for u in urls)
        assert all("ap.api.riotgames.com" in u for u in urls if "match" in u)

    def test_skins_uses_content_v1_contents(self, riot_key, monkeypatch):
        urls = []

        def handler(request):
            urls.append(str(request.url))
            return httpx.Response(
                200,
                json={
                    "version": "v1",
                    "skins": [
                        {
                            "id": "skin-1",
                            "name": "default",
                            "localizedNames": {"en-US": "Prime Vandal"},
                            "assetName": "primevandal",
                            "assetPath": "weapons/skins/skin-1",
                        }
                    ],
                },
            )

        async def go():
            client = router(handler)
            monkeypatch.setattr(riot, "_client", client)
            try:
                return await riot.get_skins()
            finally:
                await client.aclose()

        skins = run(go())
        assert "/val/content/v1/contents" in urls[0]
        # VAL-CONTENT-V1 routes by VALORANT_REGION, not RIOT_PLATFORM.
        assert "ap.api.riotgames.com" in urls[0]
        assert skins[0]["uuid"] == "skin-1"
        assert skins[0]["displayName"] == "Prime Vandal"
        assert not any("/val/content/v1/skins" in u for u in urls)


class TestStatusDiagnostics:
    def _handler(self, request, statuses=None):
        url = str(request.url)
        if statuses:
            for marker, code in statuses.items():
                if marker in url:
                    return httpx.Response(code, json={"message": "err"})
        if "contents" in url:
            return httpx.Response(200, json={"version": "v", "skins": []})
        if "platform-data" in url:
            return httpx.Response(
                200, json={"id": "ap", "name": "AP", "incidents": [], "maintenances": []}
            )
        return httpx.Response(404)

    def test_diagnostics_shape_and_no_key_leak(self, riot_key, monkeypatch):
        async def go():
            client = router(lambda r: self._handler(r))
            monkeypatch.setattr(riot, "_client", client)
            try:
                return await riot.diagnose_services()
            finally:
                await client.aclose()

        result = run(go())
        assert result["api_key_configured"] is True
        by_service = {s["service"]: s for s in result["services"]}
        for service in ("VAL-CONTENT-V1", "VAL-STATUS-V1"):
            s = by_service[service]
            assert s["http_status"] == 200
            assert s["access_granted"] is True
            assert isinstance(s["response_time_ms"], int)
            assert s["error"] is None
        # Player endpoints are disabled until verified RSO consent exists.
        for service in ("ACCOUNT-V1", "VAL-MATCH-V1"):
            s = by_service[service]
            assert s["access_granted"] is None
            assert s["http_status"] is None
            assert "consent" in s["error"]
        blob = json.dumps(result)
        assert FAKE_KEY not in blob
        assert "Faker" not in blob

    def test_player_endpoints_always_disabled(self, riot_key, monkeypatch):
        """ACCOUNT-V1/VAL-MATCH-V1 diagnostics stay disabled — a supplied
        Riot ID is not verified consent, so nothing is ever probed."""
        requested = []

        def handler(request):
            requested.append(str(request.url))
            return httpx.Response(200, json={})

        async def go():
            client = router(handler)
            monkeypatch.setattr(riot, "_client", client)
            try:
                return await riot.diagnose_services()
            finally:
                await client.aclose()

        result = run(go())
        by_service = {s["service"]: s for s in result["services"]}
        assert by_service["ACCOUNT-V1"]["access_granted"] is None
        assert by_service["VAL-MATCH-V1"]["access_granted"] is None
        # Only content + status endpoints were actually requested.
        assert not any("account/v1" in u or "match/v1" in u for u in requested)

    def test_error_status_mapping(self, riot_key, monkeypatch):
        codes = {
            "contents": 401,
            "platform-data": 429,
        }

        async def go():
            client = router(lambda r: self._handler(r, codes))
            monkeypatch.setattr(riot, "_client", client)
            try:
                return await riot.diagnose_services()
            finally:
                await client.aclose()

        result = run(go())
        by_service = {s["service"]: s for s in result["services"]}
        c = by_service["VAL-CONTENT-V1"]
        assert c["http_status"] == 401 and c["access_granted"] is False
        assert "invalid" in c["error"]
        s = by_service["VAL-STATUS-V1"]
        assert s["http_status"] == 429 and s["access_granted"] is None
        assert s["error"] == "rate limited"
        blob = json.dumps(result)
        assert FAKE_KEY not in blob

    def test_access_granted_interpretation(self, riot_key, monkeypatch):
        """2xx -> True, 401/403 -> False, 404/429/5xx -> None."""
        cases = {
            200: True,
            201: True,
            401: False,
            403: False,
            404: None,
            429: None,
            500: None,
            503: None,
        }
        for code, expected in cases.items():
            async def go():
                client = router(lambda r: httpx.Response(code, json={}))
                monkeypatch.setattr(riot, "_client", client)
                try:
                    return await riot._probe("X", "e", "https://x.test/")
                finally:
                    await client.aclose()

            entry = run(go())
            assert entry["http_status"] == code
            assert entry["access_granted"] is expected

    def test_network_error_gives_null_access(self, riot_key, monkeypatch):
        def handler(request):
            raise httpx.ConnectError("boom")

        async def go():
            client = router(handler)
            monkeypatch.setattr(riot, "_client", client)
            try:
                return await riot._probe("X", "e", "https://x.test/")
            finally:
                await client.aclose()

        entry = run(go())
        assert entry["http_status"] is None
        assert entry["access_granted"] is None
        assert entry["error"]

    def test_missing_api_key(self, monkeypatch):
        monkeypatch.setattr(settings, "riot_api_key", "")
        result = run(riot.diagnose_services())
        by_service = {s["service"]: s for s in result["services"]}
        for service in ("VAL-CONTENT-V1", "VAL-STATUS-V1"):
            s = by_service[service]
            assert s["error"] == "RIOT_API_KEY is not configured"
            assert s["http_status"] is None

    def test_status_endpoint_requires_debug(self, monkeypatch):
        monkeypatch.setattr(settings, "debug", False)
        with pytest.raises(HTTPException) as exc:
            run(valorant_api_router.get_status())
        assert exc.value.status_code == 403

    def test_status_endpoint_allows_debug(self, riot_key, monkeypatch):
        monkeypatch.setattr(settings, "debug", True)

        async def go():
            client = router(lambda r: self._handler(r))
            monkeypatch.setattr(riot, "_client", client)
            try:
                return await valorant_api_router.get_status()
            finally:
                await client.aclose()

        result = run(go())
        assert "services" in result

    def test_player_and_match_routes_require_consent(self):
        """Existing player/match routes enforce the same consent rules —
        disabled until verified RSO consent is implemented."""
        for endpoint in (
            valorant_api_router.get_player,
            valorant_api_router.get_matches,
        ):
            with pytest.raises(HTTPException) as exc:
                run(endpoint())
            assert exc.value.status_code == 501
