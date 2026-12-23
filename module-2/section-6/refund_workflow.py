"""Refund workflow: triage -> policy -> approver (Agent Framework), then a human approves."""
import asyncio
import os
from pathlib import Path

from agent_framework import Agent, WorkflowBuilder
from agent_framework.foundry import FoundryChatClient
from azure.identity.aio import AzureCliCredential
from dotenv import load_dotenv
from pypdf import PdfReader

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
# The policy arrives as the PDF the business publishes; pull the text out of it
POLICY = "\n".join(page.extract_text() for page in
                   PdfReader(Path(__file__).resolve().parents[1] / "data" / "policies" /
                             "cancellation-policy.pdf").pages)


async def main():
    async with AzureCliCredential() as credential:
        client = FoundryChatClient(project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                                   model=os.environ["MODEL_DEPLOYMENT_NAME"], credential=credential)
        # 1. Three agents, three executors
        triage = Agent(client=client, name="triage",
                       instructions="Classify the refund request as STANDARD (covered by policy) or EXCEPTION. "
                                    "Restate the facts: booking, departure date, days before departure, reason.")
        policy = Agent(client=client, name="policy",
                       instructions="Apply Meridian's cancellation policy to the triaged request and compute "
                                    "the refund. Policy:\n" + POLICY)
        approver = Agent(client=client, name="approver",
                         instructions="Draft the decision for a manager in 4 lines: booking, refund amount, "
                                      "policy clause, recommendation APPROVE or REVIEW.")
        # 2. Wire the graph
        workflow = (WorkflowBuilder(start_executor=triage, output_from=[approver])
                    .add_edge(triage, policy).add_edge(policy, approver).build())
        # 3. Run: the approver's answer is the workflow's output
        request = ("Refund request for MT-48213 (Lisbon, departs 2026-05-12, paid 1,840 EUR). "
                   "Today is 2026-04-20. Reason: traveler broke a leg.")
        result = await workflow.run(request)
        draft = result.get_outputs()[-1].text
        print("\n--- Decision draft ---\n" + draft)
        # 4. Human in the loop: nothing is paid without a manager
        answer = input("\nApprove this refund? [y/N] ").strip().lower()
        print("Refund approved and sent to payments." if answer == "y" else "Held for manual review.")


asyncio.run(main())
