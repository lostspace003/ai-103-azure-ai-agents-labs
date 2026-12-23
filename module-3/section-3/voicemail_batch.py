"""Part 3b: voicemail in, text out; reply text in, speech out."""
import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import AzureOpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential())
client = project.get_openai_client()
# Audio models (transcribe, text to speech) are called on the Foundry resource endpoint, not the project endpoint
audio_client = AzureOpenAI(azure_endpoint=f"https://{os.environ['FOUNDRY_RESOURCE_NAME']}.openai.azure.com",
                           azure_ad_token_provider=get_bearer_token_provider(
                               DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"),
                           api_version="2025-03-01-preview")
MODEL = os.environ["MODEL_DEPLOYMENT_NAME"]
OUT = ROOT / "out"

for audio_path in sorted(OUT.glob("voicemail_*.mp3")):
    # 1. Audio in, text out. The prompt primes the model with vocabulary it will hear.
    with audio_path.open("rb") as audio:
        heard = audio_client.audio.transcriptions.create(
            model="gpt-4o-transcribe", file=audio,
            prompt="Travel bookings, references like MT-48213, Portuguese and German names").text
    print(f"\n{audio_path.name}\n  heard: {heard}")

    # 2. Draft the reply with the chat model, in the caller's language
    reply = client.responses.create(
        model=MODEL,
        instructions="You are Meridian's phone assistant. Reply to the voicemail in the caller's "
                     "own language, in two sentences, confirming what you will do next.",
        input=heard).output_text
    print(f"  reply: {reply}")

    # 3. Reply text in, speech out
    speech = audio_client.audio.speech.create(model="gpt-4o-mini-tts", voice="coral",
                                        instructions="Warm, calm and unhurried.", input=reply)
    reply_path = OUT / audio_path.name.replace("voicemail", "reply")
    speech.write_to_file(str(reply_path))
    print(f"  wrote {reply_path.name}")
