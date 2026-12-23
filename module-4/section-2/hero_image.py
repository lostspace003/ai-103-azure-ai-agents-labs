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

prompt = ("Lisbon's Alfama at golden hour in spring, tiled facades and a yellow tram, "
          "travel editorial photo, warm natural light, no text, no logos")

result = client.images.generate(model=os.environ["IMAGE_DEPLOYMENT_NAME"],
                                prompt=prompt, n=1, size="1536x1024")

out = ROOT / "out"
out.mkdir(exist_ok=True)
(out / "lisbon-hero.png").write_bytes(base64.b64decode(result.data[0].b64_json))
print("wrote out/lisbon-hero.png")
