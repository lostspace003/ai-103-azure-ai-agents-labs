import os
from pathlib import Path

from azure.identity import DefaultAzureCredential, get_bearer_token_provider
from dotenv import load_dotenv
from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

# Image and video models are served on the Foundry resource endpoint, not the project endpoint
client = OpenAI(base_url=f"https://{os.environ['FOUNDRY_RESOURCE_NAME']}.openai.azure.com/openai/v1/",
                api_key=get_bearer_token_provider(
                    DefaultAzureCredential(), "https://cognitiveservices.azure.com/.default"))
import time

# Shot, subject, motion, light, mood: the more of those the prompt names, the steadier the result.
shot_prompt = ("Slow handheld push along a narrow Alfama street at golden hour, laundry strung "
               "overhead, a yellow tram crossing the frame at the end, warm low sun, unhurried "
               "and cinematic, no text on screen")

video = client.videos.create(model=os.environ["VIDEO_DEPLOYMENT_NAME"],
                             prompt=shot_prompt, size="1280x720", seconds="4")
print("job", video.id, video.status)

while video.status not in ("completed", "failed", "cancelled"):
    time.sleep(20)
    video = client.videos.retrieve(video.id)
    print(" ", video.status)

if video.status == "completed":
    out = ROOT / "out"
    out.mkdir(exist_ok=True)
    content = client.videos.download_content(video.id, variant="video")
    content.write_to_file(str(out / "lisbon-teaser.mp4"))
    print("wrote out/lisbon-teaser.mp4")
else:
    print("job did not complete:", video.status)
