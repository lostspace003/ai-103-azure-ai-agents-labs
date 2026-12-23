"""Part 4: the airport kiosk. Microphone in, gpt-4.1 answer, SSML spoken reply."""
import os
from pathlib import Path
from xml.sax.saxutils import escape

import azure.cognitiveservices.speech as speechsdk
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                          credential=DefaultAzureCredential())
chat = project.get_openai_client()
MODEL = os.environ["MODEL_DEPLOYMENT_NAME"]

# Keyless: your Entra identity (Cognitive Services User role) on the Foundry resource endpoint
speech_config = speechsdk.SpeechConfig(token_credential=DefaultAzureCredential(),
                                       endpoint=f"https://{os.environ['FOUNDRY_RESOURCE_NAME']}.cognitiveservices.azure.com/")
speech_config.speech_recognition_language = "en-GB"      # try pt-PT as well
speech_config.speech_synthesis_voice_name = "en-GB-SoniaNeural"

recognizer = speechsdk.SpeechRecognizer(
    speech_config=speech_config,
    audio_config=speechsdk.audio.AudioConfig(use_default_microphone=True))
synthesizer = speechsdk.SpeechSynthesizer(
    speech_config=speech_config,
    audio_config=speechsdk.audio.AudioOutputConfig(use_default_speaker=True))

SSML = """<speak version="1.0" xml:lang="en-GB"
    xmlns="http://www.w3.org/2001/10/synthesis"
    xmlns:mstts="http://www.w3.org/2001/mstts">
  <voice name="en-GB-SoniaNeural">
    <mstts:express-as style="friendly">{text}</mstts:express-as>
  </voice>
</speak>"""

print("Kiosk ready. Speak after the prompt; say 'goodbye' to stop.")
last_id = None
while True:
    print("\nListening...")
    result = recognizer.recognize_once_async().get()
    if result.reason == speechsdk.ResultReason.NoMatch:
        synthesizer.speak_text_async("Sorry, I did not catch that.").get()
        continue
    if result.reason == speechsdk.ResultReason.Canceled:
        print("cancelled:", result.cancellation_details.reason,
              result.cancellation_details.error_details)
        break
    print("Traveler:", result.text)
    if "goodbye" in result.text.lower():
        synthesizer.speak_text_async("Safe travels.").get()
        break

    answer = chat.responses.create(
        model=MODEL,
        instructions="You are a Meridian airport kiosk. Answer in at most two short sentences. "
                     "Spell gate numbers out as separate characters.",
        input=result.text, **({"previous_response_id": last_id} if last_id else {}))   # first turn: no previous id
    last_id = answer.id
    print("Kiosk:", answer.output_text)
    synthesizer.speak_ssml_async(SSML.format(text=escape(answer.output_text))).get()   # & or < would break SSML
