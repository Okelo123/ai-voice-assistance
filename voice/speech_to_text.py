import threading
import time

import speech_recognition as sr


recognizer = sr.Recognizer()
recognizer.pause_threshold = 1.5
recognizer.energy_threshold = 300
recognizer.dynamic_energy_threshold = True


def listen():
    microphone_opened_at = None
    started = time.perf_counter()
    try:
        try:
            with sr.Microphone() as source:
                microphone_opened_at = time.perf_counter()
                print(
                    "[STT DEBUG] Microphone opened "
                    f"(thread={threading.get_ident()})"
                )
                print("[STT] Listening...")
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = recognizer.listen(
                    source,
                    timeout=5,
                    phrase_time_limit=None,
                )
        finally:
            if microphone_opened_at is not None:
                print(
                    "[STT DEBUG] Microphone closed "
                    f"(open for {time.perf_counter() - microphone_opened_at:.3f}s)"
                )

        text = recognizer.recognize_google(audio).strip()
        print(f"[STT] Recognized: {text}")
        print(f"[STT DEBUG] Total listen time: {time.perf_counter() - started:.3f}s")
        return text

    except sr.WaitTimeoutError:
        print("[STT] No speech detected before timeout.")
        print(f"[STT DEBUG] Total listen time: {time.perf_counter() - started:.3f}s")
        return ""

    except sr.UnknownValueError:
        print("[STT] Speech could not be understood.")
        print(f"[STT DEBUG] Total listen time: {time.perf_counter() - started:.3f}s")
        return ""

    except sr.RequestError as error:
        print(f"[STT] Recognition service error: {error}")
        print(f"[STT DEBUG] Total listen time: {time.perf_counter() - started:.3f}s")
        return ""

    except Exception as error:
        print(f"[STT] Error: {error}")
        print(f"[STT DEBUG] Total listen time: {time.perf_counter() - started:.3f}s")
        return ""