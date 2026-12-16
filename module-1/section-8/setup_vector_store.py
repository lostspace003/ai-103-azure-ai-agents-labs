import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
MODEL = os.environ["MODEL_DEPLOYMENT_NAME"]
project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential())
client = project.get_openai_client()

POLICIES = Path(__file__).resolve().parents[1] / "data" / "policies"

# file_search reads the documents as they are: PDF, DOCX, MD, TXT, JSON
vector_store = client.vector_stores.create(name="meridian-policies")
for path in sorted(p for p in POLICIES.iterdir() if p.is_file()):
    with open(path, "rb") as f:
        client.vector_stores.files.upload_and_poll(vector_store_id=vector_store.id, file=f)
    print("uploaded", path.name)

print(f"\nAdd this line to labs/module-1/.env:\nVECTOR_STORE_ID={vector_store.id}")
