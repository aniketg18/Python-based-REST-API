
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

# Load the existing project's environment variables.
load_dotenv(Path(__file__).resolve().parent / ".env")

MONGODB_URI = os.getenv("MONGODB_URI")
DATABASE_NAME = os.getenv("MONGODB_DATABASE", "sample_mflix")
COLLECTION_NAME = os.getenv("MONGODB_COLLECTION", "movies")

if not MONGODB_URI:
    raise RuntimeError("MONGODB_URI is missing from .env")

# Create a reusable MongoDB client.
client = MongoClient(
    MONGODB_URI,
    serverSelectionTimeoutMS=8000,
)

# Select the existing database and collection.
database = client[DATABASE_NAME]
movies_collection = database[COLLECTION_NAME]
users_collection = database["users"]


def check_database_connection() -> dict:
    """Check connectivity and return collection information."""
    client.admin.command("ping")

    return {
        "database": DATABASE_NAME,
        "collection": COLLECTION_NAME,
        "document_count": movies_collection.count_documents({}),
    }
