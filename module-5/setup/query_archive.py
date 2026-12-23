"""Setup step C (from Module 4, Part 5c): check the index answers before the agent relies on it.

    python setup/query_archive.py
"""
import os
from pathlib import Path

from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

search = SearchClient(endpoint=f"https://{os.environ['SEARCH_SERVICE_NAME']}.search.windows.net",
                      index_name=os.environ.get("SEARCH_INDEX", "meridian-archive"),
                      credential=DefaultAzureCredential())

print("== the question the capstone asks in Part 4 ==")
for doc in search.search(search_text="Hotel Lisboa Mar agreement expires", select=["title", "content"], top=1):
    print(" ", doc["title"])
    print("   ", (doc["content"] or "").strip().replace("\n", " ")[:300])

print("\n== keyword search, with facets ==")
results = search.search(search_text="Lisbon", select=["title", "locations"], facets=["locations"], top=5)
for doc in results:
    print(" ", doc["title"], doc["locations"])
print(" facets:", results.get_facets().get("locations"))

print("\n== vector search: meaning, not words ==")
for doc in search.search(search_text="what happens if a traveller cancels late",
                         vector_queries=[{"kind": "text", "text": "late cancellation charges",
                                          "fields": "content_vector", "k": 3}],
                         select=["title"], top=3):
    print(" ", doc["title"], round(doc["@search.score"], 3))
