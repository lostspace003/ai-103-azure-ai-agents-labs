"""Part 1 check: talk to the agent running on your laptop (python agent/main.py) on port 8088.

    python client/test_local.py                       # the scripted Part 1 conversation
    python client/test_local.py "Where is MT-51877?"  # one message of your own

Works the same in PowerShell, cmd and bash, so there is no curl JSON quoting to get wrong.
"""
import json
import sys
from pathlib import Path

from openai import OpenAI

URL = "http://localhost:8088"
BOOKINGS = Path(__file__).resolve().parents[1] / "agent" / "data" / "bookings.json"

client = OpenAI(base_url=URL, api_key="local")   # the local host server does not check keys

turns = sys.argv[1:] or ["Move MT-48213 to 14 May 2026",
                         "Yes, please go ahead and change it."]
previous_id = None
for text in turns:
    print(f"\nYou:   {text}")
    try:
        response = client.responses.create(input=text,      # no model: the agent decides (a model name here
                                           # is passed on as a deployment name - 404 DeploymentNotFound)
                                           previous_response_id=previous_id)
    except Exception as exc:
        sys.exit(f"\nCould not reach {URL}: is  python agent/main.py  running in another terminal?\n{exc}")
    if response.status == "failed":
        message = response.error.message if response.error else "unknown error"
        if "DefaultAzureCredential" in message:
            message = "not signed in to Azure: run  az login  in the terminal that runs agent/main.py"
        sys.exit(f"Agent run failed: {message[:600]}")
    previous_id = response.id
    print(f"Agent: {response.output_text}")

booking = json.loads(BOOKINGS.read_text(encoding="utf-8"))["MT-48213"]
print(f"\nagent/data/bookings.json  MT-48213: departure {booking['departure']}, "
      f"return {booking['return']}, status {booking['status']}")
if booking["departure"] == "2026-05-14":
    print("CHECK passed: MT-48213 now departs 2026-05-14.")
else:
    print("Not moved yet: the agent may still be asking you to confirm. "
          "Run again with your own reply, e.g.  python client/test_local.py \"Yes, move it\"")
