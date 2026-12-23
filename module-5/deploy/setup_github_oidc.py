"""Part 5, step 3: let GitHub Actions sign in to Azure with OIDC (no secret stored anywhere).

    python deploy/setup_github_oidc.py

Needs GITHUB_REPO=owner/name in .env. Creates an Entra app registration and service principal, a
federated credential for the repository's main branch, the roles the pipeline needs, and sets the
repository variables with the GitHub CLI (gh) if it is installed and signed in; otherwise it prints them.
"""
import hashlib
import json
import os
import shutil
import subprocess
import tempfile

from azcli import assign, az, az_json, env, foundry_ids

REPO = env("GITHUB_REPO")                      # owner/name
RG = env("RESOURCE_GROUP")
APP_NAME = "meridian-github-oidc"

print(f"== App registration {APP_NAME}")
apps = az_json("ad", "app", "list", "--display-name", APP_NAME) or []
app = apps[0] if apps else az_json("ad", "app", "create", "--display-name", APP_NAME)
client_id, app_object_id = app["appId"], app["id"]
sp = az_json("ad", "sp", "show", "--id", client_id, check=False) or az_json("ad", "sp", "create", "--id", client_id)
print("  client id:", client_id)

print(f"== Federated credentials for the main branch of {REPO}")
# GitHub sends the subject either as repo:owner/name:ref:... or, for newer repositories, with the immutable IDs:
# repo:owner@<owner id>/name@<repo id>:ref:...  Register both, so either form signs in.
subjects = [f"repo:{REPO}:ref:refs/heads/main"]
gh_cli = shutil.which("gh")
if gh_cli:
    ids = subprocess.run([gh_cli, "api", f"repos/{REPO}", "--jq", ".owner.id, .id"], capture_output=True, text=True)
    if ids.returncode == 0 and len(ids.stdout.split()) == 2:
        owner_id, repo_id = ids.stdout.split()
        owner, name = REPO.split("/")
        subjects.append(f"repo:{owner}@{owner_id}/{name}@{repo_id}:ref:refs/heads/main")
existing = {c.get("subject") for c in az_json("ad", "app", "federated-credential", "list", "--id", app_object_id) or []}
for i, subject in enumerate(subjects):
    if subject in existing:
        print("  exists ", subject)
        continue
    fd, path = tempfile.mkstemp(suffix=".json")
    with os.fdopen(fd, "w") as f:
        json.dump({"name": "github-main-" + hashlib.sha1(subject.encode()).hexdigest()[:8], "issuer": "https://token.actions.githubusercontent.com",
                   "subject": subject, "audiences": ["api://AzureADTokenExchange"]}, f)
    az("ad", "app", "federated-credential", "create", "--id", app_object_id, "--parameters", f"@{path}", "-o", "none")
    os.remove(path)
    print("  created", subject)

print("== Roles for the pipeline identity")
account_id, _ = foundry_ids()
acr_id = az("acr", "show", "-n", env("ACR_NAME"), "-g", RG, "--query", "id", "-o", "tsv")
web_id = az("webapp", "show", "-n", env("WEB_APP_NAME"), "-g", RG, "--query", "id", "-o", "tsv", check=False)
principal = sp["id"]
assign(principal, "ServicePrincipal", "Contributor", acr_id, "pipeline")          # az acr build queues a run
assign(principal, "ServicePrincipal", "AcrPush", acr_id, "pipeline")
assign(principal, "ServicePrincipal", "Foundry Project Manager", account_id, "pipeline")
assign(principal, "ServicePrincipal", "Foundry User", account_id, "pipeline")
if web_id:
    assign(principal, "ServicePrincipal", "Website Contributor", web_id, "pipeline")
else:
    print("  !! web app not found: run deploy/deploy_web.py first, then this script again")

account = az_json("account", "show")
variables = {
    "AZURE_CLIENT_ID": client_id,
    "AZURE_TENANT_ID": account["tenantId"],
    "AZURE_SUBSCRIPTION_ID": account["id"],
    "FOUNDRY_PROJECT_ENDPOINT": env("FOUNDRY_PROJECT_ENDPOINT"),
    "TOOLBOX_ENDPOINT": os.environ.get("TOOLBOX_ENDPOINT", ""),
    "ACR_NAME": env("ACR_NAME"),
    "AGENT_NAME": env("AGENT_NAME", "meridian-agent"),
    "WEB_APP_NAME": env("WEB_APP_NAME"),
    "MODEL_DEPLOYMENT_NAME": env("MODEL_DEPLOYMENT_NAME", "gpt-4.1"),
}

print(f"\n== Repository variables for {REPO}")
gh = shutil.which("gh")
for name, value in variables.items():
    if gh and value:
        ok = subprocess.run([gh, "variable", "set", name, "--body", value, "--repo", REPO],
                            capture_output=True, text=True).returncode == 0
        print(f"  {'set ' if ok else 'FAILED'}  {name}={value}")
    else:
        print(f"  {name}={value}")
if not gh:
    print("\ngh not found: add these in GitHub > repository > Settings > Secrets and variables > "
          "Actions > Variables tab > New repository variable.")
