"""The same travel agent, rebuilt with the Agent Framework: tools are plain Python functions."""
import asyncio
import os
import sys
from pathlib import Path

from agent_framework import Agent, tool
from agent_framework.foundry import FoundryChatClient
from azure.identity.aio import AzureCliCredential
from dotenv import load_dotenv

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common import bookings  # noqa: E402

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


@tool
def get_booking(booking_id: str) -> str:
    """Return the itinerary for a Meridian booking reference (MT-#####)."""
    return bookings.lookup(booking_id)


@tool
def change_booking(booking_id: str, new_date: str) -> str:
    """Move a Meridian booking to a new departure date (YYYY-MM-DD)."""
    return bookings.reschedule(booking_id, new_date)


async def main():
    async with AzureCliCredential() as credential:
        client = FoundryChatClient(project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                                   model=os.environ["MODEL_DEPLOYMENT_NAME"], credential=credential)
        agent = Agent(client=client, name="TravelAgent",
                      instructions="You are Meridian's travel agent. Look the booking up before changing it "
                                   "and confirm the new dates.",
                      tools=[get_booking, change_booking])
        session = agent.create_session()          # the session keeps the conversation
        print("Type quit to exit.")
        while True:
            text = input("\nYou: ").strip()
            if text.lower() in ("quit", "exit"):
                break
            result = await agent.run(text, session=session)
            print("\nAgent:", result.text)


asyncio.run(main())
