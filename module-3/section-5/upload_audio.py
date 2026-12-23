"""Part 5a: put the voicemails in Blob Storage, where the Speech MCP server reads them from."""
import os
from pathlib import Path

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

service = BlobServiceClient(account_url=os.environ["STORAGE_ACCOUNT_URL"],
                            credential=DefaultAzureCredential())
container = service.get_container_client(os.environ["AUDIO_CONTAINER"])
if not container.exists():
    container.create_container()

for path in sorted((ROOT / "out").glob("voicemail_*.mp3")):
    with path.open("rb") as f:
        container.upload_blob(name=path.name, data=f, overwrite=True)
    print("uploaded", path.name)
print("\nContainer:", container.url)
