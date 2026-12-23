"""Part 3, once per resource: tell Content Understanding which deployments play which model."""
import os
from pathlib import Path

from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
client = ContentUnderstandingClient(endpoint=os.environ["FOUNDRY_ENDPOINT"],
                                    credential=DefaultAzureCredential())

# model name -> your deployment of it (analyzers name models, the resource maps them to deployments)
defaults = client.update_defaults(model_deployments={
    "gpt-4.1": os.environ["MODEL_DEPLOYMENT_NAME"],
    "text-embedding-3-large": os.environ["EMBEDDING_DEPLOYMENT_NAME"],
})
for model, deployment in defaults.model_deployments.items():
    print(f"{model} -> {deployment}")
