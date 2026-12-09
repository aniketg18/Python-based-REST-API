
import json
from time import perf_counter

from database import movies_collection

LIMIT = 10_000

# 1. Fetch 10,000 movies, sorted by title.
start = perf_counter()

movies = list(
    movies_collection.find({})
    .sort("title", 1)
    .limit(LIMIT)
)

fetch_time = perf_counter() - start

# 2. Count all matching documents, as the API currently does.
start = perf_counter()

total_count = movies_collection.count_documents({})

count_time = perf_counter() - start

# 3. Convert MongoDB ObjectIds into JSON-compatible strings.
start = perf_counter()

for movie in movies:
    movie["_id"] = str(movie["_id"])

conversion_time = perf_counter() - start

# 4. Approximate the cost and size of JSON serialization.
start = perf_counter()

payload = json.dumps(
    {
        "count": total_count,
        "limit": LIMIT,
        "skip": 0,
        "sort_by": "title",
        "order": "asc",
        "filters": {"year": None, "genre": None},
        "movies": movies,
    },
    default=str,
).encode("utf-8")

serialization_time = perf_counter() - start

print(f"Records fetched: {len(movies)}")
print(f"Database fetch:  {fetch_time * 1000:.2f} ms")
print(f"Count query:     {count_time * 1000:.2f} ms")
print(f"ID conversion:   {conversion_time * 1000:.2f} ms")
print(f"JSON serialize:  {serialization_time * 1000:.2f} ms")
print(f"Payload size:    {len(payload) / (1024 * 1024):.2f} MB")
