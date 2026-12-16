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

ROOT = Path(__file__).resolve().parents[1]
QUESTIONS = [line[2:].strip()
             for line in (ROOT / "data" / "test_questions.md").read_text(encoding="utf-8").splitlines()
             if line.startswith("- ")]
VERSIONS = {
    "v1": (ROOT / "section-5" / "system_message.md").read_text(encoding="utf-8"),
    "v2": (Path(__file__).with_name("system_message_v2.md")).read_text(encoding="utf-8"),
}

for question in QUESTIONS:
    print("\n" + "=" * 78 + f"\nQ: {question}")
    for name, system in VERSIONS.items():
        response = client.responses.create(model=MODEL, instructions=system, input=question)
        print(f"\n[{name}] {response.output_text}")
