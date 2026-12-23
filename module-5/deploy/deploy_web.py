"""Part 5, step 1: create the App Service web app (system-assigned identity) and deploy web/ to it.

    python deploy/deploy_web.py

Safe to run again: it reuses the plan and the app, refreshes the settings and redeploys the code.
"""
import os
import shutil
import tempfile
from pathlib import Path

from azcli import ROOT, assign, az, env, foundry_ids

RG = env("RESOURCE_GROUP")
# The web app can live in another region than the agent: App Service quota is per region (B1 had 0 in eastus2)
LOC = os.environ.get("WEB_LOCATION") or env("LOCATION", "swedencentral")
PLAN, WEB = env("APP_SERVICE_PLAN", "meridian-plan"), env("WEB_APP_NAME")

print(f"== App Service plan {PLAN} (Linux, B1)")
if az("appservice", "plan", "show", "-n", PLAN, "-g", RG, "--query", "id", "-o", "tsv", check=False):
    print("  exists")
else:
    az("appservice", "plan", "create", "-n", PLAN, "-g", RG, "-l", LOC, "--is-linux", "--sku", "B1", "-o", "none")
    print("  created")

print(f"== Web app {WEB}")
if az("webapp", "show", "-n", WEB, "-g", RG, "--query", "id", "-o", "tsv", check=False):
    print("  exists")
else:
    for runtime in ("PYTHON:3.13", "PYTHON:3.12"):
        az("webapp", "create", "-n", WEB, "-g", RG, "-p", PLAN, "--runtime", runtime, "-o", "none", check=False)
        # (-o none prints nothing even on success, so check that the app exists instead)
        if az("webapp", "show", "-n", WEB, "-g", RG, "--query", "name", "-o", "tsv", check=False):
            print(f"  created ({runtime})")
            break
    else:
        raise SystemExit(f"could not create {WEB}: the name may be taken, change WEB_APP_NAME in .env")

principal = az("webapp", "identity", "assign", "-n", WEB, "-g", RG, "--query", "principalId", "-o", "tsv")
print("  managed identity:", principal)

az("webapp", "config", "appsettings", "set", "-n", WEB, "-g", RG, "-o", "none", "--settings",
   f"FOUNDRY_PROJECT_ENDPOINT={env('FOUNDRY_PROJECT_ENDPOINT')}",
   f"AGENT_NAME={env('AGENT_NAME', 'meridian-agent')}",
   "SCM_DO_BUILD_DURING_DEPLOYMENT=true")                    # pip install requirements.txt on deploy
az("webapp", "config", "set", "-n", WEB, "-g", RG, "-o", "none",
   "--startup-file", "python -m uvicorn app:app --host 0.0.0.0 --port 8000")   # FastAPI, not gunicorn/WSGI
print("  settings and startup command set")

print("== Role: Foundry User for the web app identity")
account_id, _ = foundry_ids()
assign(principal, "ServicePrincipal", "Foundry User", account_id, "web app identity")

print("== Deploying web/ (zip deploy, App Service installs the requirements) ...")
with tempfile.TemporaryDirectory() as tmp:
    staging = Path(tmp) / "web"
    shutil.copytree(ROOT / "web", staging, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".venv"))
    package = shutil.make_archive(str(Path(tmp) / "web"), "zip", staging)
    az("webapp", "deploy", "-n", WEB, "-g", RG, "--src-path", package, "--type", "zip", "-o", "none")

print(f"\nOpen https://{WEB}.azurewebsites.net  (first start takes 1-2 minutes; "
      "if the chat errors, wait 5 minutes for the role assignment and refresh)")
