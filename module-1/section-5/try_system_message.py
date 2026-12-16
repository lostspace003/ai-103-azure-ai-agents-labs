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

SYSTEM = (Path(__file__).with_name("system_message.md")).read_text(encoding="utf-8")

for question in [
    "Can I bring my golf bag on the Algarve escape?",
    "What is in booking MT-48213?",
    "Which shares should I buy this year?",
]:
    response = client.responses.create(model=MODEL, instructions=SYSTEM, input=question)
    print(f"\nQ: {question}\nA: {response.output_text}")
