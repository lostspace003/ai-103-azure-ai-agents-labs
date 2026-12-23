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

# The same prompt through Chat Completions, which is what open models on Foundry speak.
image = ROOT / "data" / "images" / "luggage-damage.png"
data_url = "data:image/png;base64," + base64.b64encode(image.read_bytes()).decode()

response = client.chat.completions.create(
    model=os.environ["MODEL_DEPLOYMENT_NAME"],      # or a Phi-4-multimodal-instruct deployment
    messages=[
        {"role": "system", "content": "You assess luggage damage claims."},
        {"role": "user", "content": [
            {"type": "text", "text": "Describe the damage and classify it."},
            {"type": "image_url", "image_url": {"url": data_url}},   # nested url
        ]},
    ],
)
print(response.choices[0].message.content)
