"""Conexión a MongoDB con el cliente asíncrono de PyMongo (Motor está en desuso)."""
from pymongo import AsyncMongoClient

from nutrismart_back.core.config import settings

client: AsyncMongoClient = AsyncMongoClient(
    settings.mongo_url,
    tz_aware=True,
    appname="nutrismart",
    connectTimeoutMS=5_000,
    serverSelectionTimeoutMS=5_000,
)
db = client[settings.mongo_db]
