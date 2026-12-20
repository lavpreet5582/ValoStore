from fastapi import APIRouter

from app.api.v1 import auth, items, notifications, settings, store, valorant, wishlist

router = APIRouter()
router.include_router(auth.router, prefix="/auth", tags=["auth"])
router.include_router(items.router, prefix="/items", tags=["items"])
router.include_router(valorant.router, prefix="/valorant", tags=["valorant"])
router.include_router(store.router, prefix="/store", tags=["store"])
router.include_router(wishlist.router, prefix="/wishlist", tags=["wishlist"])
router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
router.include_router(settings.router, prefix="/settings", tags=["settings"])
