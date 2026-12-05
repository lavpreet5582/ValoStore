from fastapi import APIRouter

from app.api.v1 import auth, items, valorant

router = APIRouter()
router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(items.router, prefix="/items", tags=["items"])
router.include_router(valorant.router, prefix="/valorant", tags=["valorant"])
