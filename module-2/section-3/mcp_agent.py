import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
MODEL = os.environ["MODEL_DEPLOYMENT_NAME"]
project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential())
openai = project.get_openai_client()
import json
import sys

from azure.ai.projects.models import FunctionTool, MCPTool, PromptAgentDefinition

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common import bookings  # noqa: E402

change_booking = FunctionTool(
    name="change_booking", description="Move a Meridian booking to a new departure date (YYYY-MM-DD)",
    parameters={"type": "object", "properties": {"booking_id": {"type": "string"}, "new_date": {"type": "string"}},
                "required": ["booking_id", "new_date"]})

# 1. The partner's MCP server as a tool: the service discovers and calls its tools
partner_hotels = MCPTool(
    server_label="partner-hotels",
    server_url=os.environ["PARTNER_HOTELS_MCP_URL"],
    allowed_tools=["search_rooms", "hold_room"],
    require_approval="never",
)
agent = project.agents.create_version(
    agent_name="meridian-travel-agent",
    definition=PromptAgentDefinition(
        model=MODEL,
        instructions="You are Meridian's travel agent. Use the partner-hotels tools to find and hold rooms; "
                     "confirm the hold reference to the traveler.",
        tools=[change_booking, partner_hotels],
    ),
)
AGENT = {"agent_reference": {"name": agent.name, "type": "agent_reference"}}
conversation = openai.conversations.create()


def run_turn(text):
    response = openai.responses.create(conversation=conversation.id, input=text, extra_body=AGENT)
    while True:
        calls = [i for i in response.output if i.type == "function_call"]   # your functions only
        mcp_calls = [i for i in response.output if i.type == "mcp_call"]     # ran on the server already
        for c in mcp_calls:
            print(f"  [MCP {c.name}({c.arguments})]")
        if not calls:
            return response
        outputs = [{"type": "function_call_output", "call_id": c.call_id,
                    "output": bookings.reschedule(**json.loads(c.arguments))} for c in calls]
        response = openai.responses.create(conversation=conversation.id, input=outputs, extra_body=AGENT)


print("Try: Hold a double room in Lisbon, 14 to 16 May, 2 people.  Type quit to exit.")
while True:
    text = input("\nYou: ").strip()
    if text.lower() in ("quit", "exit"):
        break
    print("\nAgent:", run_turn(text).output_text)
