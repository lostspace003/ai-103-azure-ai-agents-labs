"""Part 5d: wire the archive and the analyzers into the agent."""
import json
import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import FunctionTool, PromptAgentDefinition
from azure.identity import DefaultAzureCredential
from azure.search.documents import SearchClient
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

credential = DefaultAzureCredential()
project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=credential)
openai = project.get_openai_client()
search = SearchClient(endpoint=os.environ["SEARCH_ENDPOINT"], index_name=os.environ["SEARCH_INDEX"],
                      credential=credential)


def search_archive(query: str) -> str:
    """Search Meridian's document archive and return the top three matches."""
    hits = search.search(search_text=query, select=["title", "content", "locations"], top=3)
    return json.dumps([{"title": h["title"], "locations": h.get("locations"),
                        "extract": (h["content"] or "")[:400]} for h in hits])


archive_tool = FunctionTool(
    name="search_archive",
    description="Search Meridian's contracts, brochures and policies",
    parameters={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]})

agent = project.agents.create_version(
    agent_name="meridian-archive-agent",
    definition=PromptAgentDefinition(
        model=os.environ["MODEL_DEPLOYMENT_NAME"],
        instructions="You answer staff questions from Meridian's archive. Always search before "
                     "answering and name the document you used.",
        tools=[archive_tool]))
AGENT = {"agent_reference": {"name": agent.name, "type": "agent_reference"}}
conversation = openai.conversations.create()

for question in ["When does the Hotel Lisboa Mar agreement expire and what is the net rate?",
                 "What does a guide do if a traveller is injured on a tour?"]:
    response = openai.responses.create(conversation=conversation.id, input=question, extra_body=AGENT)
    while True:
        calls = [i for i in response.output if i.type == "function_call"]
        if not calls:
            break
        outputs = [{"type": "function_call_output", "call_id": c.call_id,
                    "output": search_archive(**json.loads(c.arguments))} for c in calls]
        print(f"  [ran search_archive]")
        response = openai.responses.create(conversation=conversation.id, input=outputs, extra_body=AGENT)
    print(f"\nQ: {question}\nA: {response.output_text}")
