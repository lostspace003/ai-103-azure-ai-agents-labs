"""Part 5b: Speech skills as agent tools. The agent transcribes and speaks by itself."""
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import MCPTool, PromptAgentDefinition
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobSasPermissions, BlobServiceClient, generate_blob_sas
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential())
openai = project.get_openai_client()

# The Speech MCP server exposes batch transcription, synthesis and translation;
# audio goes in and out through your Blob Storage container, never through the chat.
speech = MCPTool(server_label="azure-speech",
                 server_url=os.environ["SPEECH_MCP_URL"],
                 project_connection_id=os.environ["SPEECH_CONNECTION_ID"],
                 require_approval="never")

agent = project.agents.create_version(
    agent_name="meridian-voice-agent",
    definition=PromptAgentDefinition(
        model=os.environ["MODEL_DEPLOYMENT_NAME"],
        instructions="You handle Meridian's overnight voicemails. Transcribe the recording the "
                     "user names, summarise it in one line, draft a reply in the caller's "
                     "language and synthesise it back to the audio container.",
        tools=[speech]))
print(f"Agent {agent.name} version {agent.version}")

AGENT = {"agent_reference": {"name": agent.name, "type": "agent_reference"}}
conversation = openai.conversations.create()
# The Speech service reads the recording through a short-lived, read-only SAS link (keyless: a user delegation key).
service = BlobServiceClient(account_url=os.environ["STORAGE_ACCOUNT_URL"], credential=DefaultAzureCredential())
expiry = datetime.now(timezone.utc) + timedelta(hours=1)
key = service.get_user_delegation_key(datetime.now(timezone.utc), expiry)
sas = generate_blob_sas(service.account_name, os.environ["AUDIO_CONTAINER"], "voicemail_0412.mp3",
                        user_delegation_key=key, permission=BlobSasPermissions(read=True), expiry=expiry)
recording = f"{service.url.rstrip('/')}/{os.environ['AUDIO_CONTAINER']}/voicemail_0412.mp3?{sas}"

response = openai.responses.create(
    conversation=conversation.id,
    input=f"Transcribe the voicemail at {recording}, then speak the reply as reply_0412.wav.",
    extra_body=AGENT)
for item in response.output:
    if item.type == "mcp_call":
        print(f"  [MCP {item.name}]")
print("\nAgent:", response.output_text)
