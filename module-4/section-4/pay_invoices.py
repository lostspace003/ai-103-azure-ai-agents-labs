import os
from pathlib import Path

from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
client = ContentUnderstandingClient(endpoint=os.environ["FOUNDRY_ENDPOINT"],
                                    credential=DefaultAzureCredential())

THRESHOLD = 0.9


def schedule_payment(vendor, total, due):
    print(f"  -> scheduled: {total:.2f} EUR to {vendor}, due {due}")


def route_to_reviewer(content, weak):
    names = ", ".join(f"{f}=missing" if content.fields[f].value is None
                      else f"{f}={content.fields[f].confidence:.2f}" for f in weak)
    print(f"  -> review queue (low confidence: {names})")


def analyze(invoice):
    for _ in range(3):              # now and then the service returns no content: try again
        result = client.begin_analyze_binary(analyzer_id="meridian_invoice",
                                             binary_input=invoice.read_bytes(),
                                             content_type="application/pdf").result()
        if result.contents:
            return result.contents[0]
    raise RuntimeError(f"no result for {invoice.name}")


for invoice in sorted((ROOT / "data" / "invoices").glob("*.pdf")):
    content = analyze(invoice)
    fields = content.fields
    print(f"\n{invoice.name}")
    print(f"  vendor  : {fields['VendorName'].value_string} ({fields['VendorName'].confidence:.2f})")
    print(f"  total   : {fields['InvoiceTotal'].value_number} ({fields['InvoiceTotal'].confidence:.2f})")
    print(f"  due     : {fields['DueDate'].value_date} ({fields['DueDate'].confidence:.2f})")
    print(f"  category: {fields['Category'].value_string}")
    print(f"  summary : {fields['Summary'].value_string}")

    # a value the model could not find is as weak as a low confidence (INV-2026-0418: due date "See terms")
    weak = [name for name in ("VendorName", "InvoiceTotal", "DueDate")
            if fields[name].value is None or fields[name].confidence < THRESHOLD]
    if weak:
        route_to_reviewer(content, weak)
    else:
        schedule_payment(fields["VendorName"].value_string,
                         fields["InvoiceTotal"].value_number, fields["DueDate"].value_date)
