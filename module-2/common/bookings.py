"""Meridian's booking system, simulated with data/bookings.json."""
import json
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "data" / "bookings.json"


def lookup(booking_id: str) -> str:
    """Return the itinerary for a Meridian booking reference (MT-#####) as JSON."""
    data = json.loads(PATH.read_text())
    booking = data.get(booking_id.upper().strip())
    return json.dumps(booking) if booking else json.dumps({"error": "no booking with that reference"})


def reschedule(booking_id: str, new_date: str) -> str:
    """Move a booking's departure to new_date (YYYY-MM-DD), keeping the trip length. Returns JSON."""
    from datetime import date
    data = json.loads(PATH.read_text())
    booking = data.get(booking_id.upper().strip())
    if not booking:
        return json.dumps({"error": "no booking with that reference"})
    old_dep, old_ret = date.fromisoformat(booking["departure"]), date.fromisoformat(booking["return"])
    new_dep = date.fromisoformat(new_date)
    booking["departure"], booking["return"] = new_dep.isoformat(), (new_dep + (old_ret - old_dep)).isoformat()
    booking["status"] = "rescheduled"
    PATH.write_text(json.dumps(data, indent=2))
    return json.dumps({"ok": True, "booking_id": booking_id, "departure": booking["departure"], "return": booking["return"]})
