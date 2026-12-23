"""Part 7c: wire it together. Any language in, an answer in the same language, spoken if asked."""
import csv
import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.textanalytics import TextAnalyticsClient
from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import AzureOpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

language = TextAnalyticsClient(endpoint=os.environ["LANGUAGE_ENDPOINT"],
                               credential=DefaultAzureCredential())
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
OUT.mkdir(exist_ok=True)

INSTRUCTIONS = ("You are Meridian's multilingual desk. Answer in the language given to you, "
                "in at most three sentences. Never repeat personal data back to the traveler.")

with (ROOT / "data" / "traveler_messages.csv").open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

for row in rows[:3]:
    text = row["text"]
    detected = language.detect_language([text])[0].primary_language.iso6391_name
    redacted = language.recognize_pii_entities([text])[0].redacted_text

    answer = client.responses.create(
        model=MODEL, instructions=INSTRUCTIONS,
        input=f"Reply in {detected}. Traveler message: {redacted}").output_text
    print(f"\n{row['message_id']} [{detected}] {text}\n  -> {answer}")

    speech = audio_client.audio.speech.create(model="gpt-4o-mini-tts", voice="coral",
                                        instructions="Calm, helpful, natural for the language.",
                                        input=answer)
    path = OUT / f"answer_{row['message_id']}.mp3"
    speech.write_to_file(str(path))
    print(f"  spoken: {path.name}")
