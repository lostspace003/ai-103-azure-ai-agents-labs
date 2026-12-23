"""Part 7a: detect and translate the traveler messages; transliterate one of them."""
import csv
import os
from pathlib import Path

from azure.ai.translation.text import TextTranslationClient
from azure.core.credentials import AzureKeyCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

client = TextTranslationClient(credential=AzureKeyCredential(os.environ["TRANSLATOR_KEY"]),
                               region=os.environ["TRANSLATOR_REGION"])

with (ROOT / "data" / "traveler_messages.csv").open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

# 1. Detect and translate in one call; no from_language needed
result = client.translate(body=[r["text"] for r in rows], to_language=["en", "pt"])
for row, item in zip(rows, result):
    print(f"\n{row['message_id']}  detected {item.detected_language.language} "
          f"({item.detected_language.score:.2f})")
    for t in item.translations:
        print(f"  {t.to}: {t.text}")

# 2. Transliterate: Japanese script to Latin letters
tl = client.transliterate(body=["こんにちは、予約を変更したいです。"], language="ja",
                          from_script="Jpan", to_script="Latn")
print("\ntransliterated:", tl[0].text)

# 3. What is covered today
langs = client.get_supported_languages()
print("translation languages:", len(langs.translation))
