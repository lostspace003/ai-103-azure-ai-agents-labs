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
from azure.ai.projects.models import MCPTool, PromptAgentDefinition

RETRIEVAL_INSTRUCTIONS = """You are Meridian's travel policy agent.
CRITICAL RULES:
- You must ALWAYS search the knowledge base before answering.
- You must NEVER answer from your own knowledge or training data.
- Every answer MUST include a citation in the form [Document title, section].
- If the knowledge base does not contain the answer, respond:
  "I don't have that information in our current policy documents.
   Please contact the travel desk at desk@meridian.example."
Your role is to give accurate, verifiable answers from Meridian's policy documentation."""

# Foundry IQ knowledge base, attached through its MCP endpoint
policy_kb = MCPTool(
    server_label="meridian-policy-kb",
    server_url=os.environ["KNOWLEDGE_BASE_MCP_URL"],
    project_connection_id=os.environ["SEARCH_CONNECTION_ID"],   # Entra auth to the search service
    require_approval="never",
)
agent = project.agents.create_version(
    agent_name="meridian-policy-agent",
    definition=PromptAgentDefinition(model=MODEL, instructions=RETRIEVAL_INSTRUCTIONS, tools=[policy_kb]),
)
AGENT = {"agent_reference": {"name": agent.name, "type": "agent_reference"}}
conversation = openai.conversations.create()

for question in ["Can I cancel 20 days before departure? What do I get back?",
                 "Is a golf bag free on the Algarve escape?",
                 "Do you offer travel insurance discounts?"]:          # not in the documents
    response = openai.responses.create(conversation=conversation.id, input=question, extra_body=AGENT)
    print(f"\nQ: {question}\nA: {response.output_text}")
