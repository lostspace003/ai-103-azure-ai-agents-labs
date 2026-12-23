"""Setup step A (from Module 4, Part 5a): the archive goes to Blob Storage, where the indexer can reach it.

    python setup/upload_archive.py
"""
import mimetypes
import os
from pathlib import Path

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContentSettings
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

account_url = f"https://{os.environ['STORAGE_ACCOUNT_NAME']}.blob.core.windows.net"
service = BlobServiceClient(account_url=account_url, credential=DefaultAzureCredential())
container = service.get_container_client(os.environ.get("ARCHIVE_CONTAINER", "archive"))
if not container.exists():
    container.create_container()

for path in sorted((Path(__file__).parent / "data" / "archive").iterdir()):
    content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    with path.open("rb") as f:
        container.upload_blob(name=path.name, data=f, overwrite=True,
                              content_settings=ContentSettings(content_type=content_type))
    print("uploaded", path.name)
print("\nContainer:", container.url)
