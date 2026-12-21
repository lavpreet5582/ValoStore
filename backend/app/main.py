import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.api.v1.router import router as v1_router
from app.core.config import settings
from app.core.database import client, db

logger = logging.getLogger("valostore")


async def ensure_indexes():
    """Create required collections' indexes and unique constraints."""
    await db["wishlists"].create_index(
        [("user_id", 1), ("skin_uuid", 1)], unique=True
    )
    # Unique per skin per market per rotation — the same skin may reappear
    # in a later rotation without conflicting.
    await db["store_entries"].create_index(
        [("user_id", 1), ("skin_uuid", 1), ("source", 1), ("market_type", 1), ("rotation_id", 1)],
        unique=True,
    )
    await db["store_entries"].create_index(
        [("user_id", 1), ("created_at", -1)]
    )
    # Versioned immutable snapshots: many versions may exist per rotation.
    await db["store_history"].create_index(
        [
            ("user_id", 1),
            ("market_type", 1),
            ("rotation_id", 1),
            ("provider", 1),
            ("version", 1),
        ],
        unique=True,
    )
    await db["store_history"].create_index(
        [("user_id", 1), ("captured_at", -1)]
    )
    await db["store_counters"].create_index(
        [("user_id", 1), ("market_type", 1), ("rotation_id", 1)], unique=True
    )
    await db["skin_catalogue"].create_index(
        [("skin_uuid", 1)], unique=True
    )
    await db["notification_preferences"].create_index(
        [("user_id", 1)], unique=True
    )
    await db["user_settings"].create_index(
        [("user_id", 1)], unique=True
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("CATALOG_ONLY") == "1":
        yield
        await client.close()
        return
    settings.validate()  # fail fast on missing JWT_SECRET / wildcard CORS
    try:
        await ensure_indexes()
    except PyMongoError:
        logger.exception("Failed to create required MongoDB indexes")
        raise
    yield
    await client.close()


app = FastAPI(title="ValoStore API", version="0.3.0", lifespan=lifespan)


class SafeErrorMiddleware:
    """Convert unhandled exceptions into JSON 500s.

    Must be added BEFORE CORSMiddleware so error responses still get CORS
    headers — otherwise browsers surface them as opaque "failed to fetch".
    """

    def __init__(self, asgi_app):
        self.asgi_app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.asgi_app(scope, receive, send)
            return
        try:
            await self.asgi_app(scope, receive, send)
        except Exception:
            logger.exception("Unhandled request error")
            response = JSONResponse(
                {"detail": "Internal server error"}, status_code=500
            )
            await response(scope, receive, send)


app.add_middleware(SafeErrorMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_router, prefix="/api/v1")


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/health/db")
async def health_db():
    """Database readiness probe — pings MongoDB."""
    try:
        await client.admin.command("ping")
    except PyMongoError:
        return JSONResponse(
            {"status": "unavailable"}, status_code=503
        )
    return {"status": "ok", "database": settings.database_name}

if os.getenv("CATALOG_ONLY") == "1":
    @app.middleware("http")
    async def restrict_preview(request: Request, call_next):
        path = request.url.path
        if request.method == "GET" and (
            path in {"/health", "/api/v1/valorant/weapons", "/api/v1/valorant/skins"}
            or path.startswith("/api/v1/valorant/skins/")
        ):
            return await call_next(request)
        return JSONResponse({"detail": "Catalogue preview only"}, status_code=503)
