"""Part 7b: speech translation. Speak Portuguese, read English and German, hear English."""
import os
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

RESOURCE = f"https://{os.environ['FOUNDRY_RESOURCE_NAME']}.cognitiveservices.azure.com/"
# Keyless: your Entra identity (Cognitive Services User role) on the Foundry resource endpoint
cfg = speechsdk.translation.SpeechTranslationConfig(token_credential=DefaultAzureCredential(), endpoint=RESOURCE)
cfg.speech_recognition_language = "pt-PT"
for lang in ("en", "de"):
    cfg.add_target_language(lang)

recognizer = speechsdk.translation.TranslationRecognizer(
    translation_config=cfg,
    audio_config=speechsdk.audio.AudioConfig(use_default_microphone=True))

print("Fale agora (say something in Portuguese)...")
result = recognizer.recognize_once_async().get()

if result.reason == speechsdk.ResultReason.TranslatedSpeech:
    print("heard (pt):", result.text)
    for lang, text in result.translations.items():
        print(f"  {lang}: {text}")

    # Speak the English translation back
    speech_config = speechsdk.SpeechConfig(token_credential=DefaultAzureCredential(), endpoint=RESOURCE)
    speech_config.speech_synthesis_voice_name = "en-GB-SoniaNeural"
    synthesizer = speechsdk.SpeechSynthesizer(
        speech_config=speech_config,
        audio_config=speechsdk.audio.AudioOutputConfig(use_default_speaker=True))
    synthesizer.speak_text_async(result.translations["en"]).get()
elif result.reason == speechsdk.ResultReason.NoMatch:
    print("No speech recognised.")
else:
    print("cancelled:", result.cancellation_details.reason)
