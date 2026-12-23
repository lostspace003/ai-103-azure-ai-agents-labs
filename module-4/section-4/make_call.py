import os
from pathlib import Path

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import AzureOpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

# Audio models (text to speech) are called on the Foundry resource endpoint, not the project endpoint
client = AzureOpenAI(azure_endpoint=f"https://{os.environ['FOUNDRY_RESOURCE_NAME']}.openai.azure.com",
                     azure_ad_token_provider=get_bearer_token_provider(
                         DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"),
                     api_version="2025-03-01-preview")
import re

# Turn the call script into audio so Part 4 has a real recording to analyse.
script = (ROOT / "data" / "call_script.md").read_text(encoding="utf-8")
text = re.search(r"- text: (.+)", script).group(1)

speech = client.audio.speech.create(
    model="gpt-4o-mini-tts", voice="alloy",
    instructions="Two people on a support call: agent calm, traveler frustrated. "
                 "Pause briefly where the script has three dots.",
    input=text)
out = ROOT / "out"
out.mkdir(exist_ok=True)
speech.write_to_file(str(out / "support-call.mp3"))
print("wrote out/support-call.mp3")
