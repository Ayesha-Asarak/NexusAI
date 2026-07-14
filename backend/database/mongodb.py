"""MongoDB connection for logs and unstructured data."""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from core.config import get_settings

settings = get_settings()

mongo_client: AsyncIOMotorClient | None = None


async def get_mongodb() -> AsyncIOMotorDatabase:
    global mongo_client
    if mongo_client is None:
        mongo_client = AsyncIOMotorClient(settings.mongodb_url)
    return mongo_client.get_default_database()


async def close_mongodb() -> None:
    global mongo_client
    if mongo_client:
        mongo_client.close()
        mongo_client = None
