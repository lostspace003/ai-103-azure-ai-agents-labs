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

from azure.ai.projects.models import FunctionTool, PromptAgentDefinition

sys.path.append(str(Path(__file__).resolve().parents[1]))
from common import bookings  # noqa: E402

# 1. Describe the tools the model may call (the model never runs code; you do)
get_booking = FunctionTool(
    name="get_booking",
    description="Return the itinerary for a Meridian booking reference, format MT-#####",
    parameters={"type": "object", "properties": {"booking_id": {"type": "string"}},
                "required": ["booking_id"]},
)
change_booking = FunctionTool(
    name="change_booking",
    description="Move a Meridian booking to a new departure date (YYYY-MM-DD)",
    parameters={"type": "object", "properties": {
        "booking_id": {"type": "string"}, "new_date": {"type": "string"}},
        "required": ["booking_id", "new_date"]},
)
FUNCTIONS = {"get_booking": bookings.lookup, "change_booking": bookings.reschedule}

agent = project.agents.create_version(
    agent_name="meridian-travel-agent",
    definition=PromptAgentDefinition(
        model=MODEL,
        instructions="You are Meridian's travel agent. Use get_booking before changing anything, "
                     "confirm the new date with the traveler, then call change_booking.",
        tools=[get_booking, change_booking],
    ),
)
AGENT = {"agent_reference": {"name": agent.name, "type": "agent_reference"}}
conversation = openai.conversations.create()


def run_turn(text):
    response = openai.responses.create(conversation=conversation.id, input=text, extra_body=AGENT)
    while True:
        # 2. The model answers with function calls, not text, when it needs your code
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response
        outputs = []
        for call in calls:
            result = FUNCTIONS[call.name](**json.loads(call.arguments))
            print(f"  [ran {call.name}({call.arguments}) -> {result[:80]}]")
            outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": result})
        # 3. Return the results; the agent finishes the answer
        response = openai.responses.create(conversation=conversation.id, input=outputs, extra_body=AGENT)


print("Try: What is on MT-48213?  then: Move it to 2026-05-14.  Type quit to exit.")
while True:
    text = input("\nYou: ").strip()
    if text.lower() in ("quit", "exit"):
        break
    print("\nAgent:", run_turn(text).output_text)
