"""Part 4, step 1: give the hosted agent's own Entra identity access to the Module 3 and 4 resources.

    python deploy/grant_agent_identity.py

The platform creates the agent identity when the first version is deployed; this script looks it up
(the same identity you see in Foundry portal > Agents > meridian-agent) and assigns:
  Search Index Data Reader   on the search service   (archive search)
  Storage Blob Data Reader   on the storage account  (archive blobs)
  Cognitive Services User    on the Foundry resource (Language and Speech MCP)
"""
import os
import sys

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

from azcli import assign, az, env, foundry_ids

project = AIProjectClient(endpoint=env("FOUNDRY_PROJECT_ENDPOINT"), credential=DefaultAzureCredential(),
                          allow_preview=True)
agent_name = os.environ.get("AGENT_NAME", "meridian-agent")
try:
    agent = project.agents.get(agent_name)
except Exception as exc:
    sys.exit(f"Agent {agent_name} not found: deploy version 1 first (Part 2). {exc}")

identity = agent.get("instance_identity") or {}
principal = identity.get("principal_id") or (sys.argv[1] if len(sys.argv) > 1 else None)
if not principal:
    sys.exit("No agent identity reported yet. Copy the principal (object) id from Foundry portal > Agents > "
             f"{agent_name} > Identity and run:  python deploy/grant_agent_identity.py <principal-id>")
print("agent identity:", principal)

rg = env("RESOURCE_GROUP")
account_id, _ = foundry_ids()
search_id = az("search", "service", "show", "-n", env("SEARCH_SERVICE_NAME"), "-g", rg, "--query", "id", "-o", "tsv")
storage_id = az("storage", "account", "show", "-n", env("STORAGE_ACCOUNT_NAME"), "-g", rg, "--query", "id", "-o", "tsv")

assign(principal, "ServicePrincipal", "Search Index Data Reader", search_id, "agent identity")
assign(principal, "ServicePrincipal", "Storage Blob Data Reader", storage_id, "agent identity")
assign(principal, "ServicePrincipal", "Cognitive Services User", account_id, "agent identity")
print("done: allow up to 5 minutes before testing the archive question")
