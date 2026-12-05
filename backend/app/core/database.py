from pymongo.asynchronous.mongo_client import AsyncMongoClient
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import settings

client = AsyncMongoClient(
    settings.mongodb_url,
    serverSelectionTimeoutMS=3000,
    connectTimeoutMS=3000,
)
db: AsyncDatabase = client[settings.database_name]


async def get_db() -> AsyncDatabase:
    return db
