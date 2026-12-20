from datetime import datetime

from fastapi import APIRouter, Depends, Query
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user_id
from app.core.database import get_db
from app.schemas.store import (
    StoreEntryCreate,
    StoreEntryOut,
    StoreHistoryPage,
    StoreResponse,
)
from app.services.store_service import StoreService

router = APIRouter()


@router.get("/daily", response_model=StoreResponse)
async def daily_store(
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    return await StoreService.for_db(db).daily_store(user_id)


@router.get("/night-market", response_model=StoreResponse)
async def night_market(
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    return await StoreService.for_db(db).night_market(user_id)


@router.get("/bundles", response_model=StoreResponse)
async def bundles(
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    return await StoreService.for_db(db).bundles(user_id)


@router.get("/history", response_model=StoreHistoryPage)
async def history(
    market_type: str | None = Query(default=None, pattern="^(daily|night_market|bundles)$"),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    return await StoreService.for_db(db).history(
        user_id,
        market_type=market_type,
        date_from=date_from,
        date_to=date_to,
        page=page,
        page_size=page_size,
    )


@router.post("/entries", response_model=StoreEntryOut, status_code=201)
async def add_entry(
    body: StoreEntryCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    return await StoreService.for_db(db).add_entry(user_id, body)


@router.delete("/entries/{entry_id}", status_code=204)
async def delete_entry(
    entry_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    await StoreService.for_db(db).delete_entry(user_id, entry_id)


@router.get("/wallet")
async def wallet(
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    return await StoreService.for_db(db).wallet(user_id)


@router.get("/inventory")
async def inventory(
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    return await StoreService.for_db(db).inventory(user_id)
