"""Create (or check) every Azure resource and role the capstone needs, reusing what already exists.

    python deploy/provision.py          # everything: resources, connections, roles
    python deploy/provision.py roles    # only the role assignments (run again after Part 5 creates the web app)

Safe to run more than once: anything that already exists is kept.
Needs: az login, and Owner (or Contributor + User Access Administrator) on the resource group.
"""
import os
import sys

from azcli import (ARM, CS_API, az, az_json, az_rest, assign, env, foundry_ids, me,
                   project_principal_id, save_env)

ONLY_ROLES = len(sys.argv) > 1 and sys.argv[1] == "roles"

RG = env("RESOURCE_GROUP", "rg-ai103")
LOC = env("LOCATION", "swedencentral")
FOUNDRY = env("FOUNDRY_RESOURCE")
STORAGE = env("STORAGE_ACCOUNT_NAME")
SEARCH = env("SEARCH_SERVICE_NAME")
ACR = env("ACR_NAME")
WEBAPP = env("WEB_APP_NAME")
EMBED = env("EMBEDDING_DEPLOYMENT_NAME", "text-embedding-3-large")
MODEL = env("MODEL_DEPLOYMENT_NAME", "gpt-4.1")


def step(title: str) -> None:
    print(f"\n== {title}")


# --- 0. Signed in, right subscription -------------------------------------------------------------
step("Azure CLI sign-in")
account = az_json("account", "show", check=False)
if not account:
    sys.exit("Not signed in: run  az login  (and az account set --subscription <id>) first.")
if os.environ.get("AZURE_SUBSCRIPTION_ID"):
    az("account", "set", "--subscription", os.environ["AZURE_SUBSCRIPTION_ID"])
    account = az_json("account", "show")
else:
    save_env("AZURE_SUBSCRIPTION_ID", account["id"])
print(f"  subscription {account['name']}")      # the ID stays off screen

account_id, project_id = foundry_ids()
print(f"  Foundry resource {FOUNDRY}, project {env('FOUNDRY_PROJECT')}")

if not ONLY_ROLES:
    # --- 1. Model deployments ---------------------------------------------------------------------
    step("Model deployments")
    names = [d["name"] for d in az_json("cognitiveservices", "account", "deployment", "list",
                                        "-n", FOUNDRY, "-g", RG) or []]
    print(f"  found: {', '.join(names) or 'none'}")
    if MODEL not in names:
        print(f"  !! {MODEL} is not deployed. Foundry portal > Models > Deploy model > gpt-4.1 "
              "(Global Standard, 50K TPM), named exactly as MODEL_DEPLOYMENT_NAME.")
    if EMBED not in names:
        print(f"  deploying {EMBED} ...")
        for sku in ("GlobalStandard", "Standard"):
            ok = az("cognitiveservices", "account", "deployment", "create", "-n", FOUNDRY, "-g", RG,
                    "--deployment-name", EMBED, "--model-name", "text-embedding-3-large",
                    "--model-version", "1", "--model-format", "OpenAI",
                    "--sku-name", sku, "--sku-capacity", "50", check=False)
            if ok:
                print(f"  ok  {EMBED} ({sku})")
                break
        else:
            print(f"  !! could not deploy {EMBED}: deploy text-embedding-3-large in the Foundry portal.")

    # --- 2. Storage account for the archive ---------------------------------------------------------
    step(f"Storage account {STORAGE}")
    if az("storage", "account", "show", "-n", STORAGE, "-g", RG, "--query", "id", "-o", "tsv", check=False):
        print("  exists")
    else:
        az("storage", "account", "create", "-n", STORAGE, "-g", RG, "-l", LOC, "--sku", "Standard_LRS",
           "--kind", "StorageV2", "--min-tls-version", "TLS1_2", "--allow-blob-public-access", "false",
           "-o", "none")
        print("  created")

    # --- 3. Azure AI Search (Basic), with a managed identity and Entra ID auth ------------------------
    step(f"Azure AI Search {SEARCH}")
    auth = ["--identity-type", "SystemAssigned", "--auth-options", "aadOrApiKey",
            "--aad-auth-failure-mode", "http401WithBearerChallenge", "-o", "none"]
    if az("search", "service", "show", "-n", SEARCH, "-g", RG, "--query", "id", "-o", "tsv", check=False):
        az("search", "service", "update", "-n", SEARCH, "-g", RG, *auth)
        print("  exists (identity and Entra ID auth switched on)")
    else:
        print("  creating (Basic tier, about 75 USD a month while it exists) ...")
        az("search", "service", "create", "-n", SEARCH, "-g", RG, "-l", LOC, "--sku", "basic", *auth)
        print("  created")

    # --- 4. Container Registry --------------------------------------------------------------------
    step(f"Container Registry {ACR}")
    if az("acr", "show", "-n", ACR, "-g", RG, "--query", "id", "-o", "tsv", check=False):
        print("  exists")
    else:
        az("acr", "create", "-n", ACR, "-g", RG, "-l", LOC, "--sku", "Basic", "-o", "none")
        print("  created")

    # --- 5. Project connections the toolbox uses (Entra ID, no keys) --------------------------------
    step("Project connections")
    search_id = az("search", "service", "show", "-n", SEARCH, "-g", RG, "--query", "id", "-o", "tsv")
    connections = {
        env("SEARCH_CONNECTION_NAME"): {
            "category": "CognitiveSearch", "target": f"https://{SEARCH}.search.windows.net",
            "authType": "AAD", "isSharedToAll": True,
            "metadata": {"ApiType": "Azure", "ResourceId": search_id}},
        # MCP tool connections: "RemoteTool" with the project's managed identity (the shape the Foundry tool catalog
        # creates). A plain AIServices connection made tools/list fail for both MCP servers.
        env("LANGUAGE_CONNECTION_NAME"): {
            "category": "RemoteTool", "group": "GenericProtocol", "authType": "ProjectManagedIdentity",
            "audience": "https://cognitiveservices.azure.com/",
            "target": f"https://{FOUNDRY}.cognitiveservices.azure.com/language/mcp?api-version=2025-11-15-preview",
            "isSharedToAll": True},
        env("SPEECH_CONNECTION_NAME", "ai103-speech"): {
            "category": "RemoteTool", "group": "GenericProtocol", "authType": "ProjectManagedIdentity",
            "audience": "https://cognitiveservices.azure.com/",
            "target": f"https://{FOUNDRY}.cognitiveservices.azure.com/speech/mcp?api-version=2025-11-07-preview",
            "isSharedToAll": True},
    }
    for name, props in connections.items():
        url = f"{ARM}{project_id}/connections/{name}?{CS_API}"
        if az_rest("get", url, check=False):
            print(f"  exists  {name}")
        elif az_rest("put", url, {"properties": props}, check=False):
            print(f"  created {name}")
        else:
            print(f"  !! could not create {name}: Foundry portal > Management center > Connected "
                  f"resources > New connection ({props['category']}, Microsoft Entra ID), named {name}.")

# --- 6. Role assignments ----------------------------------------------------------------------------
step("Role assignments")
storage_id = az("storage", "account", "show", "-n", STORAGE, "-g", RG, "--query", "id", "-o", "tsv", check=False)
search_id = az("search", "service", "show", "-n", SEARCH, "-g", RG, "--query", "id", "-o", "tsv", check=False)
search_mi = az("search", "service", "show", "-n", SEARCH, "-g", RG, "--query", "identity.principalId",
               "-o", "tsv", check=False)
acr_id = az("acr", "show", "-n", ACR, "-g", RG, "--query", "id", "-o", "tsv", check=False)
project_mi = project_principal_id()
web_mi = az("webapp", "identity", "show", "-n", WEBAPP, "-g", RG, "--query", "principalId",
            "-o", "tsv", check=False)
user = me()

# You: build and push images, create agent versions, build the archive index
for role in ("Foundry User", "Foundry Project Manager", "Cognitive Services User"):
    assign(user, "User", role, account_id, "you")
if acr_id:
    assign(user, "User", "AcrPush", acr_id, "you")
    assign(user, "User", "Container Registry Repository Writer", acr_id, "you")
if storage_id:
    assign(user, "User", "Storage Blob Data Contributor", storage_id, "you")
if search_id:
    assign(user, "User", "Search Service Contributor", search_id, "you")
    assign(user, "User", "Search Index Data Contributor", search_id, "you")

# The project identity: pulls the image, and reaches search, storage and Language/Speech for the toolbox
if acr_id:
    assign(project_mi, "ServicePrincipal", "Container Registry Repository Reader", acr_id, "project identity")
    assign(project_mi, "ServicePrincipal", "AcrPull", acr_id, "project identity")
if search_id:
    assign(project_mi, "ServicePrincipal", "Search Index Data Reader", search_id, "project identity")
    assign(project_mi, "ServicePrincipal", "Search Service Contributor", search_id, "project identity")
if storage_id:
    assign(project_mi, "ServicePrincipal", "Storage Blob Data Contributor", storage_id, "project identity")
assign(project_mi, "ServicePrincipal", "Cognitive Services User", account_id, "project identity")

# The search service identity: reads the archive blobs, writes the knowledge store, calls the models
if search_mi:
    if storage_id:
        assign(search_mi, "ServicePrincipal", "Storage Blob Data Contributor", storage_id, "search identity")
        assign(search_mi, "ServicePrincipal", "Storage Table Data Contributor", storage_id, "search identity")
    assign(search_mi, "ServicePrincipal", "Cognitive Services User", account_id, "search identity")
    assign(search_mi, "ServicePrincipal", "Cognitive Services OpenAI User", account_id, "search identity")

# The web app identity: calls the agent endpoint (only once Part 5 has created the web app)
if web_mi:
    assign(web_mi, "ServicePrincipal", "Foundry User", account_id, "web app identity")
else:
    print(f"  --  web app {WEBAPP} not created yet: run  python deploy/provision.py roles  after Part 5, step 1")

print("\nDone. Role assignments can take up to 5 minutes to take effect.")
