"""Talk to the deployed agent: the same Responses API, bound to the agent endpoint.

    python client/chat.py
"""
import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

# allow_preview=True is required by azure-ai-projects 2.x for agent endpoints (hosted agents are preview)
project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential(), allow_preview=True)
client = project.get_openai_client(agent_name=os.environ.get("AGENT_NAME", "meridian-agent"))

previous_id = None
print("Connected to the hosted agent. Type quit to exit.")
while True:
    text = input("\nYou: ").strip()
    if text.lower() in ("quit", "exit"):
        break
    if not text:
        continue
    chain = {"previous_response_id": previous_id} if previous_id else {}   # first turn: none (null is rejected)
    response = client.responses.create(input=text, **chain)
    previous_id = response.id                    # the platform keeps the conversation
    print("\nAgent:", response.output_text)
