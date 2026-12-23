"""OPTIONAL (from Module 2, Part 3): the simulated partner-hotels MCP server.

    python setup/partner_hotels_server.py          # serves http://localhost:8000/mcp
    devtunnel host -p 8000 --allow-anonymous        # second terminal: gives a public https URL

Put https://<id>-8000.<region>.devtunnels.ms/mcp into PARTNER_HOTELS_MCP_URL in .env *before*
running deploy/create_toolbox.py, and keep both terminals open while you test the agent.
The partner sends its inventory as a CSV rate sheet: setup/data/hotels.csv
"""
import csv
from pathlib import Path

from mcp.server.fastmcp import FastMCP

CSV_PATH = Path(__file__).resolve().parent / "data" / "hotels.csv"
with CSV_PATH.open(newline="", encoding="utf-8") as f:
    HOTELS = [{**row,
               "price_per_night": float(row["price_per_night"]),
               "available": row["available"].strip().lower() == "true"}
              for row in csv.DictReader(f)]
HOLDS = {}
mcp = FastMCP("partner-hotels", host="0.0.0.0", port=8000)


@mcp.tool()
def search_rooms(city: str, check_in: str, check_out: str, guests: int = 2) -> list[dict]:
    """Available rooms in a city for the given dates (YYYY-MM-DD)."""
    return [h for h in HOTELS if h["city"].lower() == city.lower() and h["available"]]


@mcp.tool()
def hold_room(hotel_id: str, check_in: str, check_out: str, guests: int = 2) -> dict:
    """Hold a room for 24 hours. Returns a hold reference."""
    hotel = next((h for h in HOTELS if h["hotel_id"] == hotel_id), None)
    if not hotel or not hotel["available"]:
        return {"error": "room not available"}
    ref = f"HOLD-{len(HOLDS) + 1001}"
    HOLDS[ref] = {"hotel": hotel["name"], "check_in": check_in, "check_out": check_out, "guests": guests}
    return {"hold_reference": ref, **HOLDS[ref], "expires_in_hours": 24}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
