"""Part 1: make sense of the inbox. Language, entities, PII and sentiment for 20 messages."""
import csv
import os
from pathlib import Path

from azure.ai.textanalytics import TextAnalyticsClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

client = TextAnalyticsClient(endpoint=os.environ["LANGUAGE_ENDPOINT"],
                             credential=DefaultAzureCredential())

with (ROOT / "data" / "inbox.csv").open(newline="", encoding="utf-8") as f:
    messages = list(csv.DictReader(f))
docs = [m["body"] for m in messages]

# One call per skill per batch: the service accepts at most 5 documents per request for
# entities and PII (10 for sentiment), so send the 20 messages in batches of 5
languages, sentiments, entities, redacted = [], [], [], []
for i in range(0, len(docs), 5):
    batch = docs[i:i + 5]
    languages += client.detect_language(batch)
    sentiments += client.analyze_sentiment(batch)
    entities += client.recognize_entities(batch)
    redacted += client.recognize_pii_entities(batch)

out = ROOT / "out"
out.mkdir(exist_ok=True)
with (out / "inbox_analysis.csv").open("w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["message_id", "language", "sentiment", "entities", "redacted_body"])
    for msg, lang, sent, ent, pii in zip(messages, languages, sentiments, entities, redacted):
        found = "; ".join(f"{e.category}:{e.text}" for e in ent.entities)
        writer.writerow([msg["message_id"], lang.primary_language.iso6391_name,
                         sent.sentiment, found, pii.redacted_text])
        print(f"{msg['message_id']}  {lang.primary_language.iso6391_name}  {sent.sentiment:9}  {found[:60]}")

print(f"\nWrote {(out / 'inbox_analysis.csv').relative_to(ROOT)}")
