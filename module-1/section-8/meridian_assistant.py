import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
import openai

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
MODEL = os.environ["MODEL_DEPLOYMENT_NAME"]
project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential())
client = project.get_openai_client()
SYSTEM = (Path(__file__).resolve().parents[1] / "section-5" / "system_message.md").read_text(encoding="utf-8")
import json

BOOKINGS = json.loads((Path(__file__).resolve().parents[1] / "data" / "bookings.json").read_text())


def get_booking(reference: str) -> str:
    """Look up a Meridian booking by reference (MT-#####)."""
    booking = BOOKINGS.get(reference.upper().strip())
    return json.dumps(booking) if booking else json.dumps({"error": "no booking with that reference"})


FUNCTIONS = {"get_booking": get_booking}

TOOLS = [
    {"type": "code_interpreter", "container": {"type": "auto"}},
    {"type": "web_search"},
    {"type": "file_search", "vector_store_ids": [os.environ["VECTOR_STORE_ID"]]},
    {"type": "function", "name": "get_booking",
     "description": "Look up a Meridian booking by its reference, format MT-#####.",
     "parameters": {"type": "object",
                    "properties": {"reference": {"type": "string"}},
                    "required": ["reference"]}},
]


def run_turn(text, previous_id):
    """One user turn: call the model, run any function calls, return the final response."""
    response = client.responses.create(model=MODEL, instructions=SYSTEM, input=text,
                                       tools=TOOLS, previous_response_id=previous_id or openai.omit)
    while True:
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return response
        outputs = []
        for call in calls:
            result = FUNCTIONS[call.name](**json.loads(call.arguments))
            print(f"  [ran {call.name}({call.arguments})]")
            outputs.append({"type": "function_call_output", "call_id": call.call_id, "output": result})
        response = client.responses.create(model=MODEL, instructions=SYSTEM, input=outputs,
                                           tools=TOOLS, previous_response_id=response.id)


if __name__ == "__main__":
    last_id = None
    print("Meridian assistant with tools. Type quit to exit.")
    while True:
        text = input("\nYou: ").strip()
        if text.lower() in ("quit", "exit"):
            break
        response = run_turn(text, last_id)
        used = [item.type for item in response.output if item.type.endswith("_call")]
        if used:
            print("  [tools:", ", ".join(used) + "]")
        print("\nAssistant:", response.output_text)
        last_id = response.id
