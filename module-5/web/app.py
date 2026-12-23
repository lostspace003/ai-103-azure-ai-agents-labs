"""Meridian's web front end. Runs on App Service with a managed identity; no keys anywhere.

Local test:  cd web  then  python -m uvicorn app:app --port 8000   (uses your az login)
"""
import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

try:                                             # local runs: read ../.env; App Service uses app settings
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
except ImportError:
    pass

project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential(), allow_preview=True)
agent = project.get_openai_client(agent_name=os.environ.get("AGENT_NAME", "meridian-agent"))

app = FastAPI(title="Meridian assistant")


class Turn(BaseModel):
    message: str
    previous_id: str | None = None


@app.post("/chat")
def chat(turn: Turn):
    chain = {"previous_response_id": turn.previous_id} if turn.previous_id else {}   # null is rejected
    response = agent.responses.create(input=turn.message, **chain)
    return {"reply": response.output_text, "id": response.id}


@app.get("/healthz")
def healthz():
    return {"ok": True}


app.mount("/", StaticFiles(directory=Path(__file__).with_name("static"), html=True), name="static")
