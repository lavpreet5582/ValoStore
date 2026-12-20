from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import router as v1_router
from app.core.database import client, db


async def ensure_indexes():
    """Create collections' indexes and unique constraints."""
    await db["wishlists"].create_index(
        [("user_id", 1), ("skin_uuid", 1)], unique=True
    )
    await db["store_entries"].create_index(
        [("user_id", 1), ("created_at", -1)]
    )
    await db["store_entries"].create_index(
        [("user_id", 1), ("skin_uuid", 1), ("source", 1)], unique=True
    )
    await db["store_history"].create_index(
        [("user_id", 1), ("kind", 1), ("rotation", 1)], unique=True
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
    try:
        await ensure_indexes()
    except Exception:
        # Index creation is best-effort; the API still works without it.
        pass
    yield
    client.close()


app = FastAPI(title="ValoStore API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_router, prefix="/api/v1")


@app.get("/health")
def health_check():
    return {"status": "ok"}
