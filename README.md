# AI-103 labs: build and ship AI agents on Microsoft Azure

The hands-on labs for the AI-103 video course. Watch a lesson, then build the same thing yourself in Python.

- **Videos:** [AI-103 playlist on YouTube](https://www.youtube.com/playlist?list=PLN7zc56kuCqI)
- **Full course on Udemy:** [AI-103: build and ship AI agents on Microsoft Azure](https://www.udemy.com/course/ai-103-build-and-ship-ai-agents-on-microsoft-azure/)
- **Gennoor Learning Studio:** [gennoor.com/studio/ai-103](https://www.gennoor.com/studio/ai-103)

## Start here

1. Read [Before you start](Before%20you%20start.pdf): the accounts, tools and Azure resources the labs use, and what they cost.
2. New to Azure, Python or VS Code? Follow the three guides in [setup](setup).
3. Select **Code**, then **Download ZIP**, and unpack it. Where a guide says `labs/module-1`, it means the folder `module-1` here, and the same for the other modules.
   The capstone folder (`capstone new` in some places) is `module-5`.
4. Follow the lab guide in `module-1`, then go on in order. Later labs reuse resources from earlier ones.

## The labs

Everything happens at Meridian Travel Group, an invented travel company.

| Lab | You build | Lab guide | Demo guide |
|---|---|---|---|
| [1](module-1) | Meridian's customer assistant: first call, chat loop, tools, policy search and guardrails | [PDF](module-1/Module%201%20-%20Lab%20guide.pdf) | [PDF](module-1/Module%201%20-%20Demo%20guide.pdf) |
| [2](module-2) | Meridian's booking agent: a function tool, a hotels MCP server, policy answers with Foundry IQ, a refund workflow, a trip planner and tracing | [PDF](module-2/Module%202%20-%20Lab%20guide.pdf) | [PDF](module-2/Module%202%20-%20Demo%20guide.pdf) |
| [3](module-3) | Ears and a voice for the agent: inbox analysis, voicemails, a talking kiosk, a phone agent and translation | [PDF](module-3/Module%203%20-%20Lab%20guide.pdf) | [PDF](module-3/Module%203%20-%20Demo%20guide.pdf) |
| [4](module-4) | Eyes for the agent: damage photos, marketing images, photo tagging, invoices, calls and a searchable archive | [PDF](module-4/Module%204%20-%20Lab%20guide.pdf) | [PDF](module-4/Module%204%20-%20Demo%20guide.pdf) |
| [5](module-5) | The capstone: the agent in a container, versioned, with its own identity, a web app and a GitHub Actions pipeline | [PDF](module-5/Capstone%20-%20Lab%20guide.pdf) | |

## Which video goes with which lab

The module video shows every lesson of the lab in order. The topic videos are shorter and cover one subject each. [Full course in one video](https://youtu.be/oGNlFxoblLs).

| Lab | Module video | Topic videos |
|---|---|---|
| 1 | [Module 1](https://youtu.be/5dv8f68BxWc) | [Set Up for Azure AI: Account, Python and VS Code](https://youtu.be/V2xVNthSoAg)<br>[Microsoft Foundry Explained: Portal, Models, Keys, Deployment](https://youtu.be/zYvglKWUnqI)<br>[Build Your First Azure AI Chat App in Python](https://youtu.be/4wLyzH3BrlY)<br>[Give an LLM Tools: Web Search, File Search, Functions](https://youtu.be/VdUPL_TBX04)<br>[Prompt Engineering vs RAG vs Fine-Tuning, with a Test](https://youtu.be/JQtxCrp_Xmg)<br>[AI Guardrails: Block Jailbreaks and Prompt Attacks](https://youtu.be/fSAI32vDyT4) |
| 2 | [Module 2](https://youtu.be/pHmHtd5yVUM) | [What Is an AI Agent? Build One That Takes Action](https://youtu.be/M1AL4z2uVyE)<br>[MCP Explained: Build a Server and Connect It to an Agent](https://youtu.be/uOjGxl88GNo)<br>[Foundry IQ: Agents That Answer from Your Documents](https://youtu.be/1DUU6r6NiHc)<br>[Multi-Agent Workflows in Python with Human Approval](https://youtu.be/t_sCbAoI7SU)<br>[AI Agents in Production: Trace and Evaluate](https://youtu.be/49-FI6YsL-s) |
| 3 | [Module 3](https://youtu.be/xzV2YhtK1Vg) | [Azure Language in Python: Triage a Multilingual Inbox](https://youtu.be/r93WDjBqrYE)<br>[Azure Speech in Python: Build a Kiosk That Talks](https://youtu.be/HW8lSB5mNW0)<br>[Build Real-Time Voice Agents with Azure Voice Live](https://youtu.be/-f7-pdIHVUs)<br>[Translate Text and Speech with Azure AI in Python](https://youtu.be/xzaxkMt6WlQ) |
| 4 | [Module 4](https://youtu.be/0mN0RRJrNVo) | [AI That Sees and Creates: Photos and Images on Azure](https://youtu.be/xsT3dnl6eb8)<br>[Turn Photos, Invoices and Calls into Data with Azure AI](https://youtu.be/bvxczUPpJEY)<br>[Azure AI Search: Make Old Documents Searchable by an Agent](https://youtu.be/fhVSzcWQzMM) |
| 5 | [Module 5](https://youtu.be/LN4Z5rHttU0) | [Ship an AI Agent: From Laptop to Hosted Agent on Azure](https://youtu.be/f1xV8lNh8R8)<br>[AI Agent Identity, CI/CD and Safe Rollback on Azure](https://youtu.be/aC0RKOAiJEw) |

## Good to know

- Lab 4, the video clip step: Microsoft retired the Sora 2 model in Foundry on 2 November 2026, so that step no longer runs as written. Read it to see how a video job works, then go on with the next step.
- Copy `.env.example` to `.env` and put your own values there. `.env` is never uploaded: `.gitignore` keeps it out.
- The code signs in with `az login`, so it needs no keys. The one exception is the text translation step in lab 3, which reads a Translator key from your `.env`.
- Azure resources cost money while they exist. The guides end with the clean-up steps.
- The guides also list a Word copy and a knowledge check. Those come with the full course.
- All names, bookings and policies are invented.

© Gennoor Tech. Use these files for your own learning. Please do not resell or republish them.
