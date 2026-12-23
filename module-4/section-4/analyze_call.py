import os
from pathlib import Path

from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
client = ContentUnderstandingClient(endpoint=os.environ["FOUNDRY_ENDPOINT"],
                                    credential=DefaultAzureCredential())

# Audio uses the same pattern as documents and images: one analyzer, one schema, fields out.
definition = {
    "description": "Meridian support calls",
    "baseAnalyzerId": "prebuilt-audio",
    "fieldSchema": {"fields": {
        "BookingReference": {"type": "string", "method": "generate",
                             "description": "Booking reference in the form MT-#####"},
        "Reason":           {"type": "string", "method": "classify",
                             "enum": ["Baggage", "Booking change", "Payment", "Complaint", "Other"]},
        "Sentiment":        {"type": "string", "method": "classify",
                             "enum": ["Positive", "Neutral", "Negative"]},
        "Commitments":      {"type": "array", "method": "generate",
                             "items": {"type": "string"},
                             "description": "What the agent promised to do, one per item"},
        "Summary":          {"type": "string", "method": "generate",
                             "description": "Two sentences for the case file"},
    }},
    "models": {"completion": os.environ["MODEL_DEPLOYMENT_NAME"],
               "embedding": os.environ["EMBEDDING_DEPLOYMENT_NAME"]},
}
client.begin_create_analyzer("meridian_call", resource=definition, allow_replace=True).result()

recording = ROOT / "out" / "support-call.mp3"
for _ in range(3):                  # now and then the service returns no content: try again
    result = client.begin_analyze_binary(analyzer_id="meridian_call",
                                         binary_input=recording.read_bytes(),
                                         content_type="audio/mpeg").result()
    if result.contents:
        break
content = result.contents[0]
print("booking   :", content.fields["BookingReference"].value_string)
print("reason    :", content.fields["Reason"].value_string)
print("sentiment :", content.fields["Sentiment"].value_string)
print("promises  :", [c.value_string for c in content.fields["Commitments"].value_array])
print("summary   :", content.fields["Summary"].value_string)
print("\ntranscript (first 300 chars):\n", content.markdown[:300])
