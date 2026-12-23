"""Part 6's agent with OpenTelemetry traces sent to the project's Application Insights."""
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


async def main():
    async with AzureCliCredential() as credential:
        client = FoundryChatClient(project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                                   model=os.environ["MODEL_DEPLOYMENT_NAME"], credential=credential)
        # 1. One call: reads the Application Insights connection string attached to the project and
        #    sends traces, metrics and logs to Azure Monitor (prompts included: dev only)
        await client.configure_azure_monitor(enable_sensitive_data=True)

        agent = Agent(client=client, name="TravelAgent", tools=[get_booking],
                      instructions="You are Meridian's travel agent.")
        result = await agent.run("What is on booking MT-51877, and how many nights is it?")
        print(result.text)
        print("\nOpen the Foundry portal > Observability > Tracing (or Application Insights > "
              "Transaction search) and find the invoke_agent span with its tool call. "
              "Traces take 1-2 minutes to appear.")


asyncio.run(main())
