# Meridian agent, in production (capstone)

The AI-103 capstone in one self-contained folder: the agent, the deployment scripts, the web front end,
the GitHub Actions pipeline, **and** the Azure resources and archive data it reuses from Modules 2 to 4.
The full step-by-step guide is [`Capstone - Lab guide.pdf`](Capstone%20-%20Lab%20guide.pdf). Where it says `capstone new`, it means this folder.

```
GitHub -> Actions -> Container Registry -> hosted agent version
                              |
traveler -> App Service web app -> agent endpoint (Responses) -> toolbox (MCP) -> AI Search archive,
                                                                  web search, Language, Speech, partner hotels
```

## Before you start

Sections 1 to 3 of **AI-103 - Before you start** done: resource group `rg-ai103`, the Foundry resource,
the `meridian` project, `gpt-4.1` deployed. You need Owner on the resource group, Python 3.11+,
Azure CLI 2.80+ and Git. Docker is not needed. Every command below runs from this folder.

## The whole run, in order

| Part | Commands | Check |
|---|---|---|
| **Setup** | `az login`<br>`python -m venv .venv` then `.venv\Scripts\activate` (macOS/Linux: `source .venv/bin/activate`)<br>`pip install -r requirements.txt`<br>`copy .env.example .env` and edit it (unique names!)<br>`git init -b main && git add -A && git commit -m "Meridian agent"` | |
| **0 · Resources and archive** | `python deploy/provision.py`<br>`python setup/upload_archive.py`<br>`python setup/create_index.py`<br>`python setup/query_archive.py` | indexer success, 5 documents |
| **1 · Run locally** | terminal 1: `python agent/main.py`<br>terminal 2: `python client/test_local.py`<br>then `git checkout agent/data/bookings.json` | MT-48213 departs 2026-05-14 |
| **2 · Build and version** | `python deploy/build_image.py 1`<br>`python deploy/create_version.py 1` | `status: active` |
| **3 · Call the endpoint** | `python client/chat.py` | multi-turn works |
| **4 · Identity and toolbox** | `python deploy/grant_agent_identity.py`<br>`python deploy/create_toolbox.py`<br>`python deploy/build_image.py 2`<br>`python deploy/create_version.py 2`<br>`python client/chat.py` ("When does the Hotel Lisboa Mar agreement expire?") | 31 March 2027 |
| **5 · Web and pipeline** | `python deploy/deploy_web.py`<br>push to GitHub, set `GITHUB_REPO` in `.env`<br>`python deploy/setup_github_oidc.py`<br>edit `agent/instructions.md`, commit, push | new version + web app redeployed |

Optional: the Module 2 partner-hotels MCP server (`python setup/partner_hotels_server.py` plus
`devtunnel host -p 8000 --allow-anonymous`), with its URL + `/mcp` in `PARTNER_HOTELS_MCP_URL` before Part 4.

## What is in the folder

| Folder | What it is |
|---|---|
| `agent/` | The agent: tools, instructions, the Responses host server, Dockerfile, sample bookings |
| `client/` | `test_local.py` (Part 1, local agent) and `chat.py` (Parts 3-4, hosted agent) |
| `deploy/` | `provision.py` (resources, connections, roles), `build_image.py`, `create_version.py`, `grant_agent_identity.py`, `create_toolbox.py` + `toolbox.yaml`, `deploy_web.py`, `setup_github_oidc.py`, `azcli.py` (shared helper) |
| `setup/` | The data the capstone depends on: Module 4 archive files + index scripts, Module 2 partner-hotels server + `hotels.csv` |
| `web/` | FastAPI front end for App Service, with a one-page chat UI |
| `.github/workflows/ship.yml` | Build, version, deploy on every push to main (skipped until Part 5 sets the variables) |

## Clean up

`az webapp stop -n <WEB_APP_NAME> -g rg-ai103` between sessions; at the end of the course
`az group delete -n rg-ai103 --yes --no-wait` (the search service is about 75 USD a month while it exists).
