"""Part 2: the same Language skills, as tools the agent calls itself."""
import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import MCPTool, PromptAgentDefinition
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential())
openai = project.get_openai_client()

LANGUAGE_MCP = (f"https://{os.environ['FOUNDRY_RESOURCE_NAME']}.cognitiveservices.azure.com"
                "/language/mcp?api-version=2025-11-15-preview")

# 1. The Language MCP server as a tool: every Language skill, no SDK calls in your code
language = MCPTool(server_label="azure-language",
                   server_url=LANGUAGE_MCP,
                   project_connection_id=os.environ["LANGUAGE_CONNECTION_ID"],
                   require_approval="never")

agent = project.agents.create_version(
    agent_name="meridian-inbox-agent",
    definition=PromptAgentDefinition(
        model=os.environ["MODEL_DEPLOYMENT_NAME"],
        instructions="You triage Meridian's inbox. For each message: detect the language, "
                     "redact personal data, summarise the request in one line, and name the "
                     "team that should answer (bookings, baggage, payments).",
        tools=[language]))
print(f"Agent {agent.name} version {agent.version}")

AGENT = {"agent_reference": {"name": agent.name, "type": "agent_reference"}}
conversation = openai.conversations.create()

message = ("Triage this message:\n"
           "Ola, preciso mudar a reserva MT-48213 para 14 de maio. "
           "Ligue-me para o +351 912 345 678.")
response = openai.responses.create(conversation=conversation.id, input=message, extra_body=AGENT)
for item in response.output:
    if item.type == "mcp_call":
        print(f"  [MCP {item.name}]")
print("\nAgent:", response.output_text)
