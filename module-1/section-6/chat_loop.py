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

last_response_id = None            # the Responses API keeps the conversation
print("Meridian assistant (Responses API). Type quit to exit.")
while True:
    text = input("\nYou: ").strip()
    if text.lower() in ("quit", "exit"):
        break
    response = client.responses.create(
        model=MODEL,
        instructions=SYSTEM,
        input=text,
        previous_response_id=last_response_id or openai.omit,
    )
    print("\nAssistant:", response.output_text)
    last_response_id = response.id
