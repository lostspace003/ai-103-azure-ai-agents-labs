import os
from pathlib import Path

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

# Image and video models are served on the Foundry resource endpoint, not the project endpoint
client = OpenAI(base_url=f"https://{os.environ['FOUNDRY_RESOURCE_NAME']}.openai.azure.com/openai/v1/",
                api_key=get_bearer_token_provider(
                    DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"))
import base64

# The lab needs photos. Generate them once with an image model instead of hunting for stock images.
SAMPLES = {
    "luggage-damage.png": "Photo of a grey hard-shell suitcase on an airport baggage hall floor, "
                          "one corner cracked and a wheel snapped off, harsh overhead light, "
                          "documentary style, no text",
    "room-214.png": "Hotel room photo, sea-view double, white bedding, balcony door open to the "
                    "Atlantic, morning light, real-estate listing style, no people, no text",
    "room-118.png": "Hotel room photo, small standard double with a desk and a tiled floor, warm "
                    "lamp light, city window, real-estate listing style, no people, no text",
    "suite-301.png": "Hotel family suite photo, two beds and a sofa, wooden floor, river view, "
                     "bright daylight, real-estate listing style, no people, no text",
}
out = ROOT / "data" / "images"
out.mkdir(parents=True, exist_ok=True)

for name, prompt in SAMPLES.items():
    result = client.images.generate(model=os.environ["IMAGE_DEPLOYMENT_NAME"],
                                    prompt=prompt, n=1, size="1024x1024")
    (out / name).write_bytes(base64.b64decode(result.data[0].b64_json))
    print("wrote", name)
