from datetime import datetime

from pydantic import BaseModel, Field


class WishlistAdd(BaseModel):
    skin_uuid: str
    skin_name: str | None = None
    display_icon: str | None = None
    content_tier: str | None = None


class WishlistItem(BaseModel):
    skin_uuid: str
    skin_name: str | None = None
    display_icon: str | None = None
    content_tier: str | None = None
    added_at: datetime
    matched_in_entries: bool = False


class WishlistSearchOut(BaseModel):
    items: list[WishlistItem]


class NotificationPreferences(BaseModel):
    wishlist_alerts: bool = True
    store_refresh: bool = True
    night_market: bool = True
    bundles: bool = False
    updated_at: datetime | None = None


class NotificationPreferencesUpdate(BaseModel):
    wishlist_alerts: bool | None = None
    store_refresh: bool | None = None
    night_market: bool | None = None
    bundles: bool | None = None


class VpPack(BaseModel):
    vp_amount: int = Field(gt=0)
    inr_price: float = Field(gt=0)


class UserSettings(BaseModel):
    vp_packs: list[VpPack] = Field(default_factory=list)
    currency: str = "INR"
    updated_at: datetime | None = None


class UserSettingsUpdate(BaseModel):
    vp_packs: list[VpPack] | None = None
    currency: str | None = Field(default=None, max_length=8)
