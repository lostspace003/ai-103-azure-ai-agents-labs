"""Part 6: Voice Live. One WebSocket: microphone in, spoken answer out, barge-in handled."""
import asyncio
import os
import queue
from pathlib import Path

import numpy as np
import sounddevice as sd
from azure.ai.voicelive.aio import connect
from azure.ai.voicelive.models import (AzureStandardVoice, InputAudioFormat, Modality,
                                       RequestSession, ServerEventType, ServerVad)
from azure.identity.aio import AzureCliCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
RATE = 24000

mic_q: queue.Queue = queue.Queue()


def mic_callback(indata, frames, time_info, status):
    mic_q.put(bytes(indata))


async def main():
    speaker = sd.RawOutputStream(samplerate=RATE, channels=1, dtype="int16")
    speaker.start()
    async with AzureCliCredential() as credential:
        # Voice Live lives on the Foundry resource endpoint, not the project endpoint
        endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"].split("/api/projects")[0]
        async with connect(endpoint=endpoint, credential=credential, model="gpt-realtime") as conn:
            await conn.session.update(session=RequestSession(
                modalities=[Modality.TEXT, Modality.AUDIO],
                instructions="You are Meridian's phone assistant. Keep answers under three "
                             "sentences and confirm booking references back to the caller.",
                voice=AzureStandardVoice(name="en-US-Ava:DragonHDLatestNeural"),
                input_audio_format=InputAudioFormat.PCM16,
                turn_detection=ServerVad(silence_duration_ms=500)))

            async def send_mic():
                with sd.RawInputStream(samplerate=RATE, channels=1, dtype="int16",
                                       blocksize=int(RATE * 0.04), callback=mic_callback):
                    while True:
                        chunk = await asyncio.get_running_loop().run_in_executor(None, mic_q.get)
                        await conn.input_audio_buffer.append(audio=chunk)

            pump = asyncio.create_task(send_mic())
            print("Call connected. Speak; interrupt any time. Ctrl+C to hang up.")
            try:
                async for event in conn:
                    if event.type == ServerEventType.INPUT_AUDIO_BUFFER_SPEECH_STARTED:
                        speaker.stop(); speaker.start()          # caller interrupted
                    elif event.type == ServerEventType.RESPONSE_AUDIO_DELTA:
                        speaker.write(np.frombuffer(event.delta, dtype=np.int16))
                    elif event.type == ServerEventType.RESPONSE_AUDIO_TRANSCRIPT_DONE:
                        print("Agent:", event.transcript)       # what the agent just said
                    elif event.type == ServerEventType.RESPONSE_DONE:
                        print("turn complete")
            finally:
                pump.cancel()


asyncio.run(main())
