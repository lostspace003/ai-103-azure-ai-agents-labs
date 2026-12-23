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
from azure.ai.projects.models import PromptAgentDefinition

# 1. Define the agent: every create_version call is a new, immutable version
agent = project.agents.create_version(
    agent_name="meridian-travel-agent",
    definition=PromptAgentDefinition(
        model=MODEL,
        instructions="You are Meridian Travel Group's travel agent. "
                     "Confirm dates and budget before you change or book anything. "
                     "Ask for the booking reference (MT-#####) when a traveler mentions a trip.",
    ),
)
print(f"Agent {agent.name} version {agent.version} ready")

# 2. Talk to it over the Responses API; the conversation keeps the history
conversation = openai.conversations.create()
AGENT = {"agent_reference": {"name": agent.name, "type": "agent_reference"}}
print("Type quit to exit.")
while True:
    text = input("\nYou: ").strip()
    if text.lower() in ("quit", "exit"):
        break
    response = openai.responses.create(conversation=conversation.id, input=text, extra_body=AGENT)
    print("\nAgent:", response.output_text)
