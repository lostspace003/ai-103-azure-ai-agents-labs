"""Sequential orchestration: flights -> hotel -> policy. Each agent builds on the previous output."""
import asyncio
import csv
import json
import os
from pathlib import Path

from agent_framework import Agent, tool
from agent_framework.foundry import FoundryChatClient
from agent_framework.orchestrations import SequentialBuilder
from azure.identity.aio import AzureCliCredential
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
with (Path(__file__).resolve().parents[1] / "data" / "hotels.csv").open(newline="", encoding="utf-8") as f:
    HOTELS = [{**row, "price_per_night": float(row["price_per_night"]),
               "available": row["available"].strip().lower() == "true"} for row in csv.DictReader(f)]


@tool
def search_flights(origin: str, destination: str, date: str) -> str:
    """Return flight options for a route and date (simulated)."""
    return json.dumps([{"flight": "MT101", "depart": "07:45", "arrive": "10:20", "price_eur": 149},
                       {"flight": "MT205", "depart": "18:10", "arrive": "20:45", "price_eur": 99}])


@tool
def search_hotels(city: str) -> str:
    """Return partner hotel rooms available in a city."""
    return json.dumps([h for h in HOTELS if h["city"].lower() == city.lower() and h["available"]])


async def main():
    async with AzureCliCredential() as credential:
        client = FoundryChatClient(project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                                   model=os.environ["MODEL_DEPLOYMENT_NAME"], credential=credential)
        # 1. Specialists with narrow instructions
        flights = Agent(client=client, name="flights", tools=[search_flights],
                        instructions="Pick the best flights for the trip. Use the search_flights tool. Be brief.")
        hotel = Agent(client=client, name="hotel", tools=[search_hotels],
                      instructions="Add a hotel from the partner list that fits the budget. Use search_hotels.")
        policy = Agent(client=client, name="policy",
                       instructions="Check the plan against the budget. Flag any overspend and give a total.")
        # 2. Pattern: sequential, output flows from one agent to the next
        workflow = SequentialBuilder(participants=[flights, hotel, policy],
                                     output_from=[flights, hotel, policy]).build()
        # 3. Run: every specialist's answer is an output, in order
        result = await workflow.run("Plan Lisbon from London, 14 to 16 May 2026, 2 people, budget 1,800 EUR.")
        for response in result.get_outputs():
            for msg in response.messages:
                print(f"\n[{msg.author_name}] {msg.text}")


asyncio.run(main())
