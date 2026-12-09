
from pprint import pprint

from database import movies_collection

print("\n--- EXISTING INDEXES ---")
for index in movies_collection.list_indexes():
    print(index)

print("\n--- QUERY EXECUTION PLAN ---")

explain_result = movies_collection.database.command(
    "explain",
    {
        "find": movies_collection.name,
        "filter": {},
        "sort": {"title": 1},
        "limit": 10_000,
    },
    verbosity="executionStats",
)

stats = explain_result.get("executionStats", {})

print("Documents returned:", stats.get("nReturned"))
print("Documents examined:", stats.get("totalDocsExamined"))
print("Index keys examined:", stats.get("totalKeysExamined"))
print("Server execution time (ms):", stats.get("executionTimeMillis"))

print("\n--- WINNING QUERY PLAN ---")
pprint(explain_result.get("queryPlanner", {}).get("winningPlan"))
