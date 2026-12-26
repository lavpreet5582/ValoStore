import asyncio
from unittest.mock import AsyncMock, MagicMock
import pytest
from fastapi import HTTPException
from bson import ObjectId
from app.api.v1.auth import delete_account
from app.core.security import hash_password
from app.schemas.auth import DeleteAccountIn


@pytest.mark.parametrize("password", ["wrong", "sample-password", "é"*50])
def test_delete_scope(password):
    user = {"_id": ObjectId(), "password_hash": hash_password("sample-password")}
    db = MagicMock()
    session = db.client.start_session.return_value.__aenter__.return_value
    async def transaction(callback):
        await callback(session)
    session.with_transaction = transaction
    tables = {key: AsyncMock() for key in (
        "users", "wishlists", "store_entries", "store_history", "store_counters",
        "notification_preferences", "user_settings")}
    db.__getitem__.side_effect = tables.__getitem__
    operation = delete_account(DeleteAccountIn(password=password), user, db)
    if password != "sample-password":
        with pytest.raises(HTTPException) as exc:
            asyncio.run(operation)
        assert exc.value.status_code == 403
        db.client.start_session.assert_not_called()
        return
    asyncio.run(operation)
    tables.pop("users").delete_one.assert_awaited_once_with(user, session=session)
    for table in tables.values():
        table.delete_many.assert_awaited_once_with(
            {"user_id": str(user["_id"])}, session=session)
