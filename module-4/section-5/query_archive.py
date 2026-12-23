"""Part 5c: query the index the way an application would."""
import os
from pathlib import Path

from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

search = SearchClient(endpoint=os.environ["SEARCH_ENDPOINT"], index_name=os.environ["SEARCH_INDEX"],
                      credential=DefaultAzureCredential())

print("== keyword search, with facets ==")
results = search.search(search_text="Lisbon", select=["title", "locations"],
                        facets=["locations"], top=5)
for doc in results:
    print(" ", doc["title"], doc["locations"])
print(" facets:", results.get_facets().get("locations"))

print("\n== vector search: meaning, not words ==")
for doc in search.search(search_text="what happens if a traveller cancels late",
                         vector_queries=[{"kind": "text", "text": "late cancellation charges",
                                          "fields": "content_vector", "k": 3}],
                         select=["title"], top=3):
    print(" ", doc["title"], round(doc["@search.score"], 3))
