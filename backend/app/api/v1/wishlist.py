from fastapi import APIRouter, Depends, Query
from pymongo.asynchronous.database import AsyncDatabase

from app.api.deps import get_current_user_id
from app.core.database import get_db
from app.schemas.wishlist import WishlistAdd, WishlistItem
from app.services.wishlist_service import WishlistService

router = APIRouter()


@router.get("", response_model=list[WishlistItem])
async def list_wishlist(
    q: str | None = Query(default=None, description="Filter by skin name"),
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    items = await WishlistService(db).list_items(user_id)
    if q:
        needle = q.lower()
        items = [
            i
            for i in items
            if needle in (i.skin_name or "").lower()
            or needle in i.skin_uuid.lower()
        ]
    return items


@router.post("", response_model=WishlistItem, status_code=201)
async def add_to_wishlist(
    body: WishlistAdd,
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    return await WishlistService(db).add(user_id, body)


@router.delete("/{skin_uuid}", status_code=204)
async def remove_from_wishlist(
    skin_uuid: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncDatabase = Depends(get_db),
):
    await WishlistService(db).remove(user_id, skin_uuid)
