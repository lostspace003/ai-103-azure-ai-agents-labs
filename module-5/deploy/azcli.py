"""Small helpers shared by the deploy/ scripts: read .env, run the Azure CLI, assign roles.

Python instead of bash so every script runs the same on Windows, macOS and Linux.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from dotenv import load_dotenv, set_key

ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = ROOT / ".env"
load_dotenv(ENV_FILE)

AZ = shutil.which("az") or shutil.which("az.cmd")


def env(name: str, default: str | None = None) -> str:
    """A value from .env, or the default; stops with a clear message when neither is set."""
    value = os.environ.get(name) or default
    if not value:
        sys.exit(f"Set {name} in .env first (see .env.example).")
    return value


def save_env(name: str, value: str) -> None:
    """Write a value back into .env so the next script picks it up."""
    if not ENV_FILE.exists():
        sys.exit("No .env file: copy .env.example to .env first.")
    set_key(str(ENV_FILE), name, value, quote_mode="never")
    os.environ[name] = value


def az(*args: str, check: bool = True) -> str:
    """Run an az command and return stdout. check=False returns '' on failure instead of stopping."""
    if not AZ:
        sys.exit("Azure CLI not found. Install it (https://aka.ms/installazurecli) and run az login.")
    result = subprocess.run([AZ, *args], capture_output=True, text=True, encoding="utf-8")
    if result.returncode != 0:
        if check:
            print(result.stderr.strip())
            sys.exit(f"az {' '.join(args[:3])} ... failed")
        return ""
    return result.stdout.strip()


def az_json(*args: str, check: bool = True):
    out = az(*args, "-o", "json", check=check)
    return json.loads(out) if out else None


def az_rest(method: str, url: str, body: dict | None = None, check: bool = True):
    """az rest with the body passed as a file, which avoids shell quoting problems on Windows."""
    args = ["rest", "--method", method, "--url", url]
    path = None
    if body is not None:
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(body, f)
        args += ["--body", f"@{path}", "--headers", "Content-Type=application/json"]
    try:
        out = az(*args, check=check)
    finally:
        if path:
            os.remove(path)
    return json.loads(out) if out else None


# Foundry roles were renamed in 2026; older tenants still show the previous names.
ROLE_FALLBACKS = {
    "Foundry User": "Azure AI User",
    "Foundry Project Manager": "Azure AI Project Manager",
}


def assign(principal_id: str, principal_type: str, role: str, scope: str, who: str) -> None:
    """Assign a role, idempotently. principal_type is User or ServicePrincipal."""
    for name in (role, ROLE_FALLBACKS.get(role)):
        if not name:
            continue
        result = subprocess.run(
            [AZ, "role", "assignment", "create", "--assignee-object-id", principal_id,
             "--assignee-principal-type", principal_type, "--role", name, "--scope", scope, "-o", "none"],
            capture_output=True, text=True, encoding="utf-8")
        if result.returncode == 0 or "RoleAssignmentExists" in result.stderr:
            print(f"  ok  {who:<22} {name}  on  {scope.rsplit('/', 1)[-1]}")
            return
        if "role" in result.stderr.lower() and "not" in result.stderr.lower() and "found" in result.stderr.lower():
            continue                                    # try the older role name
        print(f"  !!  {who:<22} {name}: {result.stderr.strip()[:300]}")
        return
    print(f"  !!  {who:<22} role {role} not found in this tenant")


def me() -> str:
    """Object id of the signed-in user."""
    return az("ad", "signed-in-user", "show", "--query", "id", "-o", "tsv")


def foundry_ids() -> tuple[str, str]:
    """(Foundry resource id, project resource id)."""
    rg, foundry, project = env("RESOURCE_GROUP"), env("FOUNDRY_RESOURCE"), env("FOUNDRY_PROJECT")
    account_id = az("cognitiveservices", "account", "show", "-n", foundry, "-g", rg,
                    "--query", "id", "-o", "tsv", check=False)
    if not account_id:
        sys.exit(f"Foundry resource {foundry} not found in {rg}. Do 'AI-103 - Before you start' first, "
                 "or fix FOUNDRY_RESOURCE / RESOURCE_GROUP in .env.")
    return account_id, f"{account_id}/projects/{project}"


ARM = "https://management.azure.com"
CS_API = "api-version=2025-06-01"


def project_principal_id() -> str:
    """The project's system-assigned managed identity: it pulls the container image."""
    _, project_id = foundry_ids()
    project = az_rest("get", f"{ARM}{project_id}?{CS_API}", check=False)
    if not project:
        sys.exit(f"Project {env('FOUNDRY_PROJECT')} not found on {env('FOUNDRY_RESOURCE')}: "
                 "check FOUNDRY_PROJECT in .env.")
    principal = (project.get("identity") or {}).get("principalId")
    if not principal:
        sys.exit("The project has no managed identity. Foundry portal: project > Settings > Identity.")
    return principal
