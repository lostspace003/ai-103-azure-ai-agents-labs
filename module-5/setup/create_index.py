"""Setup step B (from Module 4, Part 5b): data source, index, skillset and indexer, then run it.

    python setup/create_index.py

Waits for the indexer to finish and prints how many documents went in (expect 5).
"""
import os
import sys
import time
from pathlib import Path

from azure.identity import DefaultAzureCredential
from azure.search.documents.indexes import SearchIndexClient, SearchIndexerClient
from azure.search.documents.indexes.models import (
    AzureOpenAIEmbeddingSkill, AzureOpenAIVectorizer, AzureOpenAIVectorizerParameters, FieldMapping, HnswAlgorithmConfiguration, InputFieldMappingEntry,
    KeyPhraseExtractionSkill, OutputFieldMappingEntry, SearchableField, SearchField,
    SearchFieldDataType, SearchIndex, SearchIndexer, SearchIndexerDataContainer,
    SearchIndexerDataSourceConnection, SearchIndexerKnowledgeStore,
    SearchIndexerKnowledgeStoreProjection, SearchIndexerKnowledgeStoreTableProjectionSelector,
    SearchIndexerSkillset, SimpleField, VectorSearch, VectorSearchProfile)
from dotenv import load_dotenv

try:                                            # azure-search-documents 11.x (pinned in requirements)
    from azure.search.documents.indexes.models import EntityRecognitionSkill
except ImportError:                             # 12.x renamed it
    from azure.search.documents.indexes.models import EntityRecognitionSkillV3 as EntityRecognitionSkill

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
credential = DefaultAzureCredential()

SEARCH = f"https://{os.environ['SEARCH_SERVICE_NAME']}.search.windows.net"
INDEX = os.environ.get("SEARCH_INDEX", "meridian-archive")
ACCOUNT = os.environ["STORAGE_ACCOUNT_NAME"]
EMBED = os.environ.get("EMBEDDING_DEPLOYMENT_NAME", "text-embedding-3-large")
FOUNDRY = f"https://{os.environ['FOUNDRY_RESOURCE']}.openai.azure.com"
STORAGE_ID = (f"ResourceId=/subscriptions/{os.environ['AZURE_SUBSCRIPTION_ID']}"
              f"/resourceGroups/{os.environ['RESOURCE_GROUP']}"
              f"/providers/Microsoft.Storage/storageAccounts/{ACCOUNT};")

# 1. Data source: the archive container, reached with the search service's managed identity
indexers = SearchIndexerClient(SEARCH, credential)
indexers.create_or_update_data_source_connection(SearchIndexerDataSourceConnection(
    name="meridian-archive-blobs", type="azureblob", connection_string=STORAGE_ID,
    container=SearchIndexerDataContainer(name=os.environ.get("ARCHIVE_CONTAINER", "archive"))))
print("data source ready")

# 2. Index: every field says what it is for (searchable, filterable, facetable, sortable)
fields = [
    SimpleField(name="id", type=SearchFieldDataType.String, key=True),
    SearchableField(name="title", type=SearchFieldDataType.String, sortable=True),
    SearchableField(name="content", type=SearchFieldDataType.String),
    SimpleField(name="doc_type", type=SearchFieldDataType.String, filterable=True, facetable=True),
    SearchField(name="locations", type=SearchFieldDataType.Collection(SearchFieldDataType.String),
                searchable=True, filterable=True, facetable=True),
    SearchField(name="key_phrases", type=SearchFieldDataType.Collection(SearchFieldDataType.String),
                searchable=True),
    SimpleField(name="expires", type=SearchFieldDataType.DateTimeOffset, filterable=True, sortable=True),
    SearchField(name="content_vector", type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
                searchable=True, vector_search_dimensions=3072, vector_search_profile_name="hnsw-aoai"),
]
vector_search = VectorSearch(
    algorithms=[HnswAlgorithmConfiguration(name="hnsw")],
    profiles=[VectorSearchProfile(name="hnsw-aoai", algorithm_configuration_name="hnsw",
                                  vectorizer_name="aoai")],
    vectorizers=[AzureOpenAIVectorizer(vectorizer_name="aoai", parameters=AzureOpenAIVectorizerParameters(
        resource_url=FOUNDRY, deployment_name=EMBED, model_name="text-embedding-3-large"))])
SearchIndexClient(SEARCH, credential).create_or_update_index(
    SearchIndex(name=INDEX, fields=fields, vector_search=vector_search))
print("index ready:", INDEX)

# 3. Skillset: entities, key phrases and embeddings, plus a knowledge store for the enriched output
skills = [
    EntityRecognitionSkill(name="locations", categories=["Location"],
                           inputs=[InputFieldMappingEntry(name="text", source="/document/content")],
                           outputs=[OutputFieldMappingEntry(name="locations", target_name="locations")]),
    KeyPhraseExtractionSkill(name="phrases",
                             inputs=[InputFieldMappingEntry(name="text", source="/document/content")],
                             outputs=[OutputFieldMappingEntry(name="keyPhrases", target_name="key_phrases")]),
    AzureOpenAIEmbeddingSkill(name="embed", resource_url=FOUNDRY, deployment_name=EMBED,
                              model_name="text-embedding-3-large", dimensions=3072,
                              inputs=[InputFieldMappingEntry(name="text", source="/document/content")],
                              outputs=[OutputFieldMappingEntry(name="embedding", target_name="content_vector")]),
]
knowledge_store = SearchIndexerKnowledgeStore(
    storage_connection_string=STORAGE_ID,
    projections=[SearchIndexerKnowledgeStoreProjection(tables=[
        SearchIndexerKnowledgeStoreTableProjectionSelector(
            table_name="MeridianArchive", generated_key_name="docid", source="/document")])])
indexers.create_or_update_skillset(SearchIndexerSkillset(
    name="meridian-enrich", skills=skills, knowledge_store=knowledge_store))
print("skillset ready")

# 4. Indexer: run the pipeline, map the enriched values onto index fields
indexers.create_or_update_indexer(SearchIndexer(
    name="meridian-archive-indexer", data_source_name="meridian-archive-blobs",
    target_index_name=INDEX, skillset_name="meridian-enrich",
    field_mappings=[FieldMapping(source_field_name="metadata_storage_path", target_field_name="id",
                                 mapping_function={"name": "base64Encode"}),
                    FieldMapping(source_field_name="metadata_storage_name", target_field_name="title")],
    output_field_mappings=[
        FieldMapping(source_field_name="/document/locations", target_field_name="locations"),
        FieldMapping(source_field_name="/document/key_phrases", target_field_name="key_phrases"),
        FieldMapping(source_field_name="/document/content_vector", target_field_name="content_vector")]))
try:
    indexers.run_indexer("meridian-archive-indexer")
except Exception as exc:                       # already running after create: that is fine
    print("  (run requested:", str(exc).split("\n")[0][:120], ")")

print("indexer running", end="", flush=True)
for _ in range(60):
    time.sleep(10)
    status = indexers.get_indexer_status("meridian-archive-indexer")
    last = status.last_result
    if last and last.status in ("success", "transientFailure", "persistentFailure"):
        break
    print(".", end="", flush=True)
print()
if not last:
    sys.exit("indexer has not reported yet: check Search service > Indexers in the portal")
print(f"indexer {last.status}: {last.item_count} documents, {last.failed_item_count} failed")
for error in (last.errors or [])[:5]:
    print("  error:", error.error_message[:200])
if last.status != "success":
    sys.exit("fix the errors above (usually a role assignment that has not propagated: wait 5 minutes "
             "and run this script again)")
