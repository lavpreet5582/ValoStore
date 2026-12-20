from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

MarketType = Literal["daily", "night_market", "bundles"]


class StoreOffer(BaseModel):
    skin_uuid: str
    skin_name: str | None = None
    weapon_name: str | None = None
    display_icon: str | None = None
    content_tier: str | None = None
    original_price: float = Field(ge=0)
    discounted_price: float = Field(ge=0)
    discount_percentage: int = Field(ge=0, le=100)
    currency: str = "VP"
    expiration_time: datetime
    source: str
    entry_id: str | None = None


class StoreResponse(BaseModel):
    kind: str
    provider: str
    is_mock_data: bool
    rotation_id: str | None = None
    offers: list[StoreOffer]


class StoreEntryCreate(BaseModel):
    """A user-entered (manual) store offer."""

    skin_uuid: str
    skin_name: str | None = None
    weapon_name: str | None = None
    display_icon: str | None = None
    content_tier: str | None = None
    original_price: float = Field(ge=0)
    discounted_price: float = Field(ge=0)
    currency: str = "VP"
    market_type: Literal["daily", "night_market"] = "daily"
    expiration_time: datetime | None = None
    note: str | None = None


class StoreEntryOut(BaseModel):
    id: str
    skin_uuid: str
    skin_name: str | None = None
    weapon_name: str | None = None
    display_icon: str | None = None
    content_tier: str | None = None
    original_price: float
    discounted_price: float
    discount_percentage: int
    currency: str
    market_type: str
    rotation_id: str | None = None
    expiration_time: datetime
    source: str
    note: str | None = None
    created_at: datetime


class StoreHistorySnapshot(BaseModel):
    id: str
    user_id: str
    market_type: str
    rotation_id: str
    provider: str
    is_mock_data: bool
    offers: list[StoreOffer]
    captured_at: datetime
    expiration_time: datetime | None = None
    version: int = 1


class StoreHistoryPage(BaseModel):
    items: list[StoreHistorySnapshot]
    total: int
    page: int
    page_size: int


class WalletOut(BaseModel):
    provider: str
    vp_balance: float | None = None
    currency: str = "VP"
    note: str | None = None


class InventoryItemOut(BaseModel):
    skin_uuid: str
    skin_name: str | None = None
    display_icon: str | None = None
