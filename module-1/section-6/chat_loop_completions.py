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

messages = [{"role": "system", "content": SYSTEM}]   # your code keeps the history
print("Meridian assistant (Chat Completions). Type quit to exit.")
while True:
    text = input("\nYou: ").strip()
    if text.lower() in ("quit", "exit"):
        break
    messages.append({"role": "user", "content": text})
    completion = client.chat.completions.create(model=MODEL, messages=messages)
    reply = completion.choices[0].message.content
    print("\nAssistant:", reply)
    messages.append({"role": "assistant", "content": reply})
