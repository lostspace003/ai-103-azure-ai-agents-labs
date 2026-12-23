"""Register a container image as a new version of the hosted agent, then wait for it to go active.

    python deploy/create_version.py <image-tag>

Build the image first:  az acr build --registry <ACR_NAME> --platform linux/amd64 --image meridian-agent:<tag> ./agent
"""
import os
import sys
import time
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (AgentEndpointProtocol, ContainerConfiguration,
                                      HostedAgentDefinition, ProtocolVersionRecord)
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

tag = sys.argv[1] if len(sys.argv) > 1 else "1"
image = f"{os.environ['ACR_NAME']}.azurecr.io/meridian-agent:{tag}"
agent_name = os.environ.get("AGENT_NAME", "meridian-agent")

# Hosted agents are a preview feature: allow_preview=True sends the opt-in header
project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential(), allow_preview=True)

# FOUNDRY_PROJECT_ENDPOINT and APPLICATIONINSIGHTS_CONNECTION_STRING are injected by the platform
environment = {"MODEL_DEPLOYMENT_NAME": os.environ.get("MODEL_DEPLOYMENT_NAME", "gpt-4.1")}
if os.environ.get("TOOLBOX_ENDPOINT"):
    environment["TOOLBOX_ENDPOINT"] = os.environ["TOOLBOX_ENDPOINT"]
# Secrets stay out of the image and out of here: reference a project connection instead, e.g.
#   environment["PARTNER_API_KEY"] = "${{connections.partner-hotels.credentials.key}}"

agent = project.agents.create_version(
    agent_name=agent_name,
    definition=HostedAgentDefinition(
        container_configuration=ContainerConfiguration(image=image),
        cpu="1", memory="2Gi",                                  # per session sandbox
        protocol_versions=[ProtocolVersionRecord(
            protocol=AgentEndpointProtocol.RESPONSES, version="2.0.0")],   # 2.0.0: the platform passes the user + call IDs the host needs
        environment_variables=environment,
    ),
)
print(f"creating {agent_name} version {agent.version} from {image}")

while True:
    details = project.agents.get_version(agent_name=agent_name, agent_version=agent.version)
    status = details["status"]
    if status in ("active", "failed"):
        break
    print(" ", status)
    time.sleep(5)

print("status:", status)
if status == "failed":
    print("error:", details.get("error"))
    sys.exit("version failed: check the image platform (linux/amd64) and the registry role "
             "(Container Registry Repository Reader / AcrPull on the project identity: "
             "python deploy/provision.py roles)")

identity = details.get("instance_identity") or {}
if identity.get("principal_id"):
    print("agent identity (principal id):", identity["principal_id"])
