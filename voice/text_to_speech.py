from datetime import datetime
import threading
import time

import win32com.client


speaker = win32com.client.Dispatch("SAPI.SpVoice")
speaker.Rate = 0
speaker.Volume = 100

voices = speaker.GetVoices()
selected_voice_name = "Windows default"
for index in range(voices.Count):
    voice = voices.Item(index)
    voice_name = voice.GetDescription()
    print(f"[VOICE] Available: {voice_name}")

    if "zira" in voice_name.casefold():
        speaker.Voice = voice
        selected_voice_name = voice_name
        print(f"[VOICE] Selected: {voice_name}")
        break

tts_lock = threading.Lock()
engine_thread_id = threading.get_ident()


def speak(text: str) -> None:
    with tts_lock:
        started_at = datetime.now().astimezone()
        started = time.perf_counter()
        thread_id = threading.get_ident()
        print(f"[TTS DEBUG] Text received: {len(text)} characters")
        print(f"[TTS DEBUG] Voice selected: {selected_voice_name}")
        print(
            f"[TTS DEBUG] Thread: {thread_id} "
            f"(SAPI initialized on {engine_thread_id})"
        )
        print(f"[TTS DEBUG] Start time: {started_at.isoformat(timespec='milliseconds')}")
        try:
            print("[TTS] Speaking...")
            speaker.Speak(text)
            print("[TTS] Finished")
        except Exception as error:
            print(f"[TTS ERROR] {error}")
            raise
        finally:
            ended_at = datetime.now().astimezone()
            elapsed = time.perf_counter() - started
            print(f"[TTS DEBUG] End time: {ended_at.isoformat(timespec='milliseconds')}")
            print(f"[TTS DEBUG] Elapsed: {elapsed:.3f}s")
