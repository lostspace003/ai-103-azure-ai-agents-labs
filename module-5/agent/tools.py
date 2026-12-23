"""The agent's own tools. Everything else reaches it through the toolbox."""
import json
import os
from datetime import date
from pathlib import Path

from agent_framework import tool

BOOKINGS = Path(__file__).with_name("data") / "bookings.json"


@tool
def get_booking(booking_id: str) -> str:
    """Return the itinerary for a Meridian booking reference (MT-#####)."""
    data = json.loads(BOOKINGS.read_text(encoding="utf-8"))
    booking = data.get(booking_id.upper().strip())
    return json.dumps(booking or {"error": "no booking with that reference"})


@tool
def change_booking(booking_id: str, new_date: str) -> str:
    """Move a booking's departure to new_date (YYYY-MM-DD), keeping the trip length."""
    data = json.loads(BOOKINGS.read_text(encoding="utf-8"))
    booking = data.get(booking_id.upper().strip())
    if not booking:
        return json.dumps({"error": "no booking with that reference"})
    old_dep, old_ret = date.fromisoformat(booking["departure"]), date.fromisoformat(booking["return"])
    new_dep = date.fromisoformat(new_date)
    booking["departure"] = new_dep.isoformat()
    booking["return"] = (new_dep + (old_ret - old_dep)).isoformat()
    booking["status"] = "rescheduled"
    BOOKINGS.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return json.dumps({"ok": True, "booking_id": booking_id,
                       "departure": booking["departure"], "return": booking["return"]})


@tool
def describe_damage(image_base64: str) -> str:
    """Assess a photo of damaged luggage and estimate the settlement, capped at 400 EUR."""
    from azure.ai.projects import AIProjectClient
    from azure.identity import DefaultAzureCredential

    project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                              credential=DefaultAzureCredential())
    client = project.get_openai_client()
    response = client.responses.create(
        model=os.environ.get("MODEL_DEPLOYMENT_NAME", "gpt-4.1"),
        input=[{"role": "developer",
                "content": "You assess luggage damage claims. Meridian pays up to 400 EUR per bag."},
               {"role": "user", "content": [
                   {"type": "input_text", "text": "Describe the damage, classify it and estimate the settlement."},
                   {"type": "input_image", "image_url": f"data:image/png;base64,{image_base64}"}]}])
    return response.output_text
