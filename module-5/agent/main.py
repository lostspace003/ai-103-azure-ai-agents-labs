"""Meridian's agent as a Foundry hosted agent: same code as Module 2, served over the
Responses protocol on port 8088 instead of a terminal loop."""
import os
from pathlib import Path

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient, FoundryToolbox
from agent_framework_foundry_hosting import ResponsesHostServer
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

from tools import change_booking, describe_damage, get_booking

load_dotenv(Path(__file__).resolve().parents[1] / ".env")   # local runs only; no .env in the image

credential = DefaultAzureCredential()          # your az login locally, the agent identity in Azure

client = FoundryChatClient(
    project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],   # injected by the platform
    model=os.environ.get("MODEL_DEPLOYMENT_NAME", "gpt-4.1"),
    credential=credential,
)

tools = [get_booking, change_booking, describe_damage]

toolbox_endpoint = os.environ.get("TOOLBOX_ENDPOINT")
if toolbox_endpoint:                            # Language, Speech, archive search, web search
    tools.append(FoundryToolbox(credential, url=toolbox_endpoint))
    print("toolbox:", toolbox_endpoint)

agent = Agent(
    client=client,
    name="meridian-agent",
    instructions=Path(__file__).with_name("instructions.md").read_text(encoding="utf-8"),
    tools=tools,
    default_options={"store": False},           # the host server keeps the conversation history
)

ResponsesHostServer(agent).run()                # /responses and /readiness on port 8088
