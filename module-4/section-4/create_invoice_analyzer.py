import os
from pathlib import Path

from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
client = ContentUnderstandingClient(endpoint=os.environ["FOUNDRY_ENDPOINT"],
                                    credential=DefaultAzureCredential())

definition = {
    "description": "Hotel invoices from Meridian partners",
    "baseAnalyzerId": "prebuilt-document",
    "fieldSchema": {"fields": {
        "VendorName":    {"type": "string", "method": "extract",
                          "description": "Hotel issuing the invoice"},
        "InvoiceNumber": {"type": "string", "method": "extract"},
        "InvoiceTotal":  {"type": "number", "method": "extract",
                          "description": "Total amount due including VAT"},
        "DueDate":       {"type": "date", "method": "extract"},
        "Summary":       {"type": "string", "method": "generate",
                          "description": "One sentence on what was billed"},
        "Category":      {"type": "string", "method": "classify",
                          "enum": ["Accommodation", "Meals", "Transfers"]},
    }},
    # extract needs field sources + confidence turned on: the payment rule below reads the confidence
    "config": {"estimateFieldSourceAndConfidence": True, "returnDetails": True},
    "models": {"completion": os.environ["MODEL_DEPLOYMENT_NAME"],
               "embedding": os.environ["EMBEDDING_DEPLOYMENT_NAME"]},
}

poller = client.begin_create_analyzer("meridian_invoice", resource=definition, allow_replace=True)
print("analyzer ready:", poller.result().analyzer_id)
