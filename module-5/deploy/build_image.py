"""Build the agent image in Azure Container Registry (no local Docker needed).

    python deploy/build_image.py 1        # same as: az acr build --registry <ACR_NAME> --platform linux/amd64 --image meridian-agent:1 ./agent

Hosted agents run linux/amd64 images, hence the platform flag.
"""
import subprocess
import sys

from azcli import AZ, ROOT, az_json, env

tag = sys.argv[1] if len(sys.argv) > 1 else "1"
bookings = (ROOT / "agent" / "data" / "bookings.json").read_text(encoding="utf-8")
if '"rescheduled"' in bookings:
    print("note: agent/data/bookings.json still has the booking you moved in Part 1; the image will ship "
          "it that way. Reset it first with:  git checkout agent/data/bookings.json")

command = [AZ, "acr", "build", "--registry", env("ACR_NAME"), "--platform", "linux/amd64",
           "--image", f"meridian-agent:{tag}", "--no-logs", "agent"]   # relative: run from the capstone folder
print(">", " ".join(["az", *command[1:]]))
# --no-logs: the streamed build log holds characters that the CLI cannot print on a Windows console (it crashed
# with UnicodeEncodeError); the build itself runs in the registry either way, and the result is checked here.
result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
run = az_json("acr", "task", "list-runs", "-r", env("ACR_NAME"), "--top", "1")[0]
print(f"run {run['runId']}: {run['status']}  ({run.get('outputImages') and run['outputImages'][0]['repository']}:{tag})")
sys.exit(0 if run["status"] == "Succeeded" else 1)
