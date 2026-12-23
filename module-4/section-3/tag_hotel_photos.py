import os
from pathlib import Path

from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
client = ContentUnderstandingClient(endpoint=os.environ["FOUNDRY_ENDPOINT"],
                                    credential=DefaultAzureCredential())

for image in sorted((ROOT / "data" / "images").glob("*.png")):
    if image.name == "luggage-damage.png":
        continue
    poller = client.begin_analyze_binary(analyzer_id="meridian_hotel_photo",
                                         binary_input=image.read_bytes(),
                                         content_type="image/png")
    content = poller.result().contents[0]
    room = content.fields["RoomType"]
    amenities = [a.value_string for a in content.fields["Amenities"].value_array]
    print(f"\n{image.name}")
    print(f"  room type : {room.value_string}")      # image fields carry no confidence (documents do)
    print(f"  amenities : {', '.join(amenities)}")
    print(f"  view      : {content.fields['View'].value_string}")
    print(f"  alt text  : {content.fields['AltText'].value_string}")
    beds = content.fields.get("BedCount")                 # the field that step 4 adds
    if beds:
        print(f"  beds      : {beds.value_number:.0f}")
