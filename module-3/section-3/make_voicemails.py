"""Part 3a: turn the three scripts into audio with gpt-4o-mini-tts, so you have real voicemails."""
import os
import re
from pathlib import Path

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import AzureOpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

# Audio models (transcribe, text to speech) are called on the Foundry resource endpoint, not the project endpoint
client = AzureOpenAI(azure_endpoint=f"https://{os.environ['FOUNDRY_RESOURCE_NAME']}.openai.azure.com",
                     azure_ad_token_provider=get_bearer_token_provider(
                         DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"),
                     api_version="2025-03-01-preview")

scripts = (ROOT / "data" / "voicemail_scripts.md").read_text(encoding="utf-8")
out = ROOT / "out"
out.mkdir(exist_ok=True)

for name, voice, text in re.findall(r"## (\S+).*?- voice: (\S+).*?- text: ([^\n]+)", scripts, re.S):
    text = text.strip()
    speech = client.audio.speech.create(model="gpt-4o-mini-tts", voice=voice,
                                        instructions="Leave this as a phone voicemail: natural pace, slightly hurried.",
                                        input=text)
    path = out / f"{name}.mp3"
    speech.write_to_file(str(path))
    print("wrote", path.name)
