import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
MODEL = os.environ["MODEL_DEPLOYMENT_NAME"]
project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential())
client = project.get_openai_client()
SYSTEM = (Path(__file__).resolve().parents[1] / "section-5" / "system_message.md").read_text(encoding="utf-8")
# Tell the model when to use each tool
SYSTEM += ("\nTools: always run Python with code_interpreter to calculate amounts (never "
           "do arithmetic in your head). The weather at a traveler's destination is practical "
           "travel advice: answer it with web_search and name the source.")

def ask(question, tools):
    response = client.responses.create(
        model=MODEL, instructions=SYSTEM, input=question, tools=tools)
    used = [item.type for item in response.output if item.type.endswith("_call")]
    print(f"\nQ: {question}\nTools used: {used or 'none'}\nA: {response.output_text}")

# code_interpreter: the model writes and runs Python in a sandbox
ask("Split a trip costing 2,340 EUR between 3 travelers, adding a 7% booking fee. "
    "Show the arithmetic.",
    tools=[{"type": "code_interpreter", "container": {"type": "auto"}}])

# web_search: live information (Grounding with Bing; billed separately)
ask("What is the weather forecast for Lisbon this weekend?",
    tools=[{"type": "web_search"}])
