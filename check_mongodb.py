
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

# Locate .env beside this Python file.
env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)

mongodb_uri = os.getenv("mongodb+srv://aniketgaikwad1118_db_user:WA5l65XpmaoYDNMZ@learning1.u7j82ot.mongodb.net/?appName=learning1")
database_name = os.getenv("MONGODB_DATABASE", "sample_mflix")
collection_name = os.getenv("MONGODB_COLLECTION", "movies")

if not mongodb_uri:
    raise RuntimeError(
        f"MONGODB_URI was not loaded. Check this file: {env_path}"
    )

client = MongoClient(
    mongodb_uri,
    serverSelectionTimeoutMS=5000,
)

try:
    client.admin.command("ping")
    print("MongoDB connection successful.")

    database = client[database_name]
    collection = database[collection_name]

    document_count = collection.count_documents({})
    print(f"Database: {database_name}")
    print(f"Collection: {collection_name}")
    print(f"Document count: {document_count}")

    sample_movie = collection.find_one(
        {},
        {"_id": 1, "title": 1, "year": 1, "genres": 1},
    )
    print("Sample movie:", sample_movie)

finally:
    client.close()
