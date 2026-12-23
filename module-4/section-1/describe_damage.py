import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential())
client = project.get_openai_client()
import base64

image = ROOT / "data" / "images" / "luggage-damage.png"
data_url = "data:image/png;base64," + base64.b64encode(image.read_bytes()).decode()

response = client.responses.create(
    model=os.environ["MODEL_DEPLOYMENT_NAME"],
    # Each item says "type": "message" - the Foundry endpoint rejects the user item with parts without it
    input=[
        {"type": "message", "role": "developer",
         "content": "You assess luggage damage claims for Meridian Travel Group. "
                    "Meridian pays repair or replacement up to 400 EUR per bag."},
        {"type": "message", "role": "user", "content": [
            {"type": "input_text",
             "text": "Describe the damage, classify it as minor, repairable or write-off, "
                     "and estimate the settlement in EUR."},
            {"type": "input_image", "image_url": data_url},
        ]},
    ],
)
print(response.output_text)
