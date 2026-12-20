"""Manual migration runner.

Usage (from backend/):
    python migrate.py

Applies pending MongoDB migrations. Idempotent — safe to re-run.
Never executed automatically at application startup.
"""

import asyncio
import logging

from app.core.database import client, db
from app.services.migrations import migrate

logging.basicConfig(level=logging.INFO)


async def main():
    try:
        report = await migrate(db)
        print("Migration report:", report)
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
