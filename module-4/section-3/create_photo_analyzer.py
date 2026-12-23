import os
from pathlib import Path

from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
client = ContentUnderstandingClient(endpoint=os.environ["FOUNDRY_ENDPOINT"],
                                    credential=DefaultAzureCredential())

# Same fields for every picture: an analyzer is a schema plus the models that fill it in.
definition = {
    "description": "Meridian hotel room photos",
    "baseAnalyzerId": "prebuilt-image",
    "fieldSchema": {"fields": {
        "RoomType":   {"type": "string", "method": "classify",
                       "enum": ["Standard double", "Sea-view double", "Family suite", "Deluxe"]},
        "Amenities":  {"type": "array", "method": "generate",
                       "items": {"type": "string"},
                       "description": "Visible amenities: balcony, desk, sofa, bath, air conditioning"},
        "View":       {"type": "string", "method": "generate",
                       "description": "What is visible through the window, in three words"},
        "Accessible": {"type": "boolean", "method": "generate",
                       "description": "True if the room looks step-free and wheelchair accessible"},
        "AltText":    {"type": "string", "method": "generate",
                       "description": "One sentence of alt text for the website"},
        "BedCount":   {"type": "number", "method": "generate",
                       "description": "How many beds are visible"},
    }},
    "models": {"completion": os.environ["MODEL_DEPLOYMENT_NAME"],
               "embedding": os.environ["EMBEDDING_DEPLOYMENT_NAME"]},
}

poller = client.begin_create_analyzer("meridian_hotel_photo", resource=definition, allow_replace=True)
analyzer = poller.result()
print("analyzer ready:", analyzer.analyzer_id)
