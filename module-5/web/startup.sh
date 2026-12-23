#!/usr/bin/env bash
# App Service startup command (deploy/deploy_web.py sets it for you):
#   az webapp config set -n <web app> -g rg-ai103 --startup-file "python -m uvicorn app:app --host 0.0.0.0 --port 8000"
python -m uvicorn app:app --host 0.0.0.0 --port 8000
