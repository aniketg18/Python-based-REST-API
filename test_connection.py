
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(env_path, override=True)

uri = os.getenv("MONGODB_URI")

if not uri:
    raise RuntimeError("MONGODB_URI is missing from .env")

try:
    client = MongoClient(uri, serverSelectionTimeoutMS=8000)

    client.admin.command("ping")
    print("SUCCESS: Connected to MongoDB Atlas.")

    db = client["sample_mflix"]
    movies = db["movies"]

    print("Database:", db.name)
    print("Collection:", movies.name)
    print("Document count:", movies.count_documents({}))

except Exception as exc:
    print("Connection failed:", type(exc).__name__)
    print("Check your URI, credentials, network access, and Atlas status.")

finally:
    if "client" in locals():
        client.close()
