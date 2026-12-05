from fastapi import APIRouter, Depends
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.core.database import get_db

router = APIRouter()


@router.get("/")
async def list_items(db: AsyncDatabase = Depends(get_db)):
    try:
        items = await db["items"].find().to_list(length=100)
    except PyMongoError:
        return []
    for item in items:
        item["id"] = str(item.pop("_id"))
    return items
