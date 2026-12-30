# JumaAI Voice Assistant Diagnostic Report

> This audit records the voice pipeline before the Business Agent improvements. See the implementation addendum at the end for the later knowledge and memory changes.

## Executive Summary

The native Windows SAPI output path works in both the standalone TTS test and a controlled run of the actual `main.py` conversation loop. In the controlled main-flow run, the user confirmed hearing the greeting, diagnostic response, and goodbye. SAPI calls blocked for the duration of each utterance, and the SAPI object was initialized and used on the same thread.

The exact reported failure in an unmocked microphone/OpenRouter conversation was not reproduced. That run was not performed because it would capture live microphone audio and send recognized speech to Google Speech Recognition and customer text to OpenRouter.

There is, however, a reproducible command-environment issue:

- Plain `python` resolves to global Python 3.14. `python test_sapi.py` and `python test_voice.py` succeed, but `python main.py` fails importing `openai`/`httpx` before the assistant starts.
- The project venv imports the application dependencies successfully. A controlled conversation using the venv and mocked speech recognition/AI completed and was audible.

This means SAPI/COM failure is not supported by the available evidence. The most important next step is to diagnose the real microphone/network run in the same project-venv process. The global-interpreter import failure is a separate confirmed issue and should be avoided by consistently launching with the venv.

## Current Architecture

| File | Responsibility and findings |
|---|---|
| `main.py` | Imports `ask_ai`, `listen`, and `speak`; prints assistant/customer messages and sequences greeting, listen, AI, response, and exit. It currently sleeps 0.5 seconds after normal responses. |
| `ai/brain.py` | Loads `.env` with `load_dotenv()`, reads `OPENROUTER_API_KEY`, creates the OpenRouter-compatible OpenAI client, and sends requests to `openai/gpt-4o-mini`. Diagnostic logs record message/response lengths and timing, not their content. |
| `voice/speech_to_text.py` | Uses SpeechRecognition and the default microphone. It calibrates ambient noise, captures audio within a microphone context manager, closes that context, then calls `recognize_google`. It returns stripped text. Diagnostic logs report microphone lifecycle and timing. |
| `voice/text_to_speech.py` | Creates one module-level `SAPI.SpVoice`, selects Zira when available, sets rate and volume, and calls synchronous `speaker.Speak(text)` under a lock. It does not print assistant response text. Diagnostic logs record character count, voice, thread, and timing. |
| `test_voice.py` | Manual smoke test that imports the project TTS module and speaks one phrase. |
| `test_sapi.py` | Separate direct SAPI smoke test; it creates its own SAPI object in its own process. |
| `requirements.txt` | Includes `pywin32` and the application dependencies. `pyttsx3` is not required by the current source. |
| `.env` | Used by `ai/brain.py` for `OPENROUTER_API_KEY`. It is ignored by `.gitignore` and is not tracked by Git. Its contents were not included in this audit. |

Project inventory also found:

- `config.py`, `ai/memory.py`, and `services/appointments.py` are empty.
- `services/email.py` contains only a module docstring.
- `data/knowledge.json` and `data/customers.json` are empty JSON containers; no current application path reads them.
- `test_tts.py` is an older manual TTS script that speaks at import time and overlaps with `test_voice.py`.
- `README.md` is only a project title. `data/voice.wav` is ignored and is not referenced by the voice pipeline.

There is one `speak()` implementation. `main.py` has one `speak()` call per assistant message path; tests call the same implementation separately. No `pyttsx3` reference remains in the application source or requirements.

## Components Tested

| Test | Result |
|---|---|
| `python -c "import win32com.client; print('SAPI OK')"` | Passed under PATH-resolved Python. |
| `python test_sapi.py` | Exit code 0; printed `[SAPI] Speaking...` and `[SAPI] Finished`. The user had also confirmed direct SAPI speech was audible. |
| `python test_voice.py` | Exit code 0; found Hazel and Zira, selected Zira, and completed `speaker.Speak`. Instrumented run took 7.690 seconds for the test phrase. |
| `python main.py` | Failed before TTS, STT, or AI execution. Global Python 3.14's `openai`/`httpx` import raised `AttributeError: 'typing.Union' object has no attribute '__module__'`. |
| Controlled `main.start_assistant()` using project venv | Passed with the real SAPI backend and mocked microphone/AI. The user confirmed hearing all three messages. Durations were 6.221, 2.791, and 4.768 seconds; SAPI initialization and speech used the same thread. |
| Mocked STT and AI checks | Passed. Logs confirmed microphone context closure before recognition and confirmed AI request/response instrumentation without network calls. |
| Pylance/compile/diff checks | No diagnostics or syntax errors in the audited Python files; compile and `git diff --check` passed. |

The unmocked `main.py` flow was not run because the live recognizer sends captured audio to Google's recognition service and the AI client sends customer text to OpenRouter. No live customer audio or text was transmitted as part of this audit.

## Working Components

- Windows SAPI imports and creates `SAPI.SpVoice`.
- Installed voices include Microsoft Hazel and Microsoft Zira; the application selects Zira.
- The direct SAPI and project TTS smoke tests complete successfully.
- In the controlled main flow, the greeting and responses were audible.
- SAPI calls take several seconds for multi-word phrases, and `[TTS] Finished` appears after the call returns.
- In both standalone and application import-order probes, `CoGetApartmentType` returned apartment value `3` (`MAINSTA`). Within each process, the thread ID at SAPI initialization matched the thread ID in `speak()`.
- The current application creates no speech worker thread. `tts_lock` serializes calls; it does not spawn a thread.
- The STT microphone is acquired with a context manager and released before `recognize_google` runs. `main.py` calls `listen()` only after `speak()` returns.
- The greeting is spoken before the first microphone acquisition. Therefore microphone capture cannot explain a silent greeting in that initial turn.
- Assistant response text is printed by `main.py`; TTS emits only diagnostic status. There is no duplicate assistant-text print in the current TTS module.

## Failed Component

The requested plain-command `python main.py` test fails at application import in this environment. It does not reach the voice pipeline. PATH resolves:

- `python` → `C:\Python314\python.exe`
- project venv → `D:\ai_voice_assistant\venv\Scripts\python.exe`

The project venv imports the required packages successfully. The user reports launching the assistant with the project venv, so the global Python failure does not by itself explain their reported venv audio symptom; it does explain why the literal plain `python main.py` test fails here.

The real-microphone plus real-AI path remains unverified in this audit. Therefore the reported silent playback in that exact path is not classified as a reproduced TTS failure.

## Root Cause Analysis

### Confirmed

1. **Interpreter mismatch affects the plain command.** Standalone speech tests work under PATH Python 3.14, while `python main.py` fails importing its OpenAI/httpx dependency stack before any voice code runs. The project venv is the working application environment.
2. **The SAPI implementation works in the main conversation path when inputs are controlled.** The same module-level speaker can speak the main greeting, a response, and goodbye after importing the AI and STT modules. The user confirmed those messages were audible.
3. **The application’s SAPI call is synchronous in the tested path.** `speaker.Speak(text)` returns after a duration consistent with the utterance, and only then does the main flow proceed.

### Not established

- No evidence showed multiple SAPI instances within the application process, a background TTS thread, or a COM apartment mismatch.
- The actual default Windows output endpoint and per-application volume/ducking state were not queried. Direct SAPI and controlled main playback were audible, so the output path works in those test conditions.
- No other application’s exclusive audio ownership was inspected.
- Since the greeting precedes microphone access, microphone contention cannot account for silence on that greeting. The real live-run audio symptom remains unobserved here.

### Important difference between standalone and main

`test_voice.py` performs one SAPI utterance and exits. The full application additionally opens the microphone, runs cloud speech recognition, and makes an OpenRouter request. The controlled main run retained the real SAPI object and conversation code but mocked those external/input operations; it was audible. The remaining untested difference is therefore the real input/network run or the environment in which that run is launched—not a demonstrated failure in `speaker.Speak`.

## Evidence

- Current `main.py` imports `speak` from `voice.text_to_speech` and prints each assistant message once.
- Current TTS initializes `speaker = win32com.client.Dispatch("SAPI.SpVoice")` once at module import and calls `speaker.Speak(text)` without async flags.
- The tested SAPI voice was `Microsoft Zira Desktop - English (United States)`.
- Standalone TTS elapsed time: 7.690 seconds.
- Controlled main elapsed times: 6.221, 2.791, and 4.768 seconds.
- In controlled main, SAPI initialization thread ID and speech thread ID matched.
- `voice/speech_to_text.py` exits the `with sr.Microphone()` block before calling `recognizer.recognize_google(audio)`.
- `python main.py` under PATH Python fails in `httpx` import; it does not print a greeting or access a microphone.
- `.env` is ignored and untracked; no credential value is reproduced here.

## Recommended Fix

1. Launch the application consistently with the project interpreter:

   ```powershell
   .\venv\Scripts\python.exe main.py
   ```

   Do not use PATH `python` for the app until its OpenAI/httpx dependency set is corrected.

2. Keep native SAPI for now. Replacing it again or adding worker threads is not supported by the test evidence.

3. To isolate the remaining live-run behavior, compare the diagnostic timestamps for one real turn while keeping customer content out of logs. Check whether the SAPI `Speak()` duration is normal and whether the microphone is closed before the AI/TTS phases.

4. If the initial greeting is silent in a venv run, check the active Windows output device, per-application volume, and audio ducking while the assistant process starts. The greeting runs before the application's first microphone open.

5. The STT log currently prints recognized customer text. Redact or remove that output before using the assistant with real customer information.

## Code Changes Required

No TTS backend change is indicated by this audit. Diagnostic instrumentation was added to:

- `voice/text_to_speech.py` — voice, thread, start/end timestamps, duration, and text length (not the text itself).
- `voice/speech_to_text.py` — microphone open/close and listening duration.
- `ai/brain.py` — request/response lengths, thread, and elapsed time (not message contents).

The next code change should be based on a reproduced failure from the venv live-input path. The environment-specific global Python import failure can be addressed separately if `python main.py` must work without activating the project venv.

## Future Improvements

- Add a controlled integration test that uses real SAPI but stubbed STT and AI, keeping external services out of tests.
- Add a separate offline microphone/device test that does not upload captured audio.
- Give the manual test scripts a consistent naming convention; retire or guard `test_tts.py` so importing it does not speak.
- Populate or remove empty placeholders (`config.py`, `ai/memory.py`, and appointment/email modules) when those features are implemented.
- Add a response fallback for empty AI output and include `bye` if it should be an exit command.
- Review local transcript logging before any customer-facing deployment.

## Follow-up Implementation Addendum

The Business Agent improvements were added after the audit above:

- `data/knowledge.json` now contains the user-confirmed company, owner, roles, services, callback policy, and explicit `null` values for pricing, working hours, and availability.
- `ai/prompts.py` now describes receptionist behavior and prohibits invented prices, availability, appointments, and guaranteed follow-up.
- `ai/memory.py` now keeps conversation history and customer details in memory for the active run only. It does not write callback details to `data/customers.json`.
- The customer profile includes a preferred callback time. During callback intake, `next_missing_detail` orders the questions as name, phone, service needed, callback preference, then preferred time if a callback is requested. Email remains optional.
- Email addresses, phone numbers, and recognized name responses are redacted from the conversation history sent to OpenRouter. The captured customer profile remains local to the running process; name-recall questions are answered locally.
- Preferred callback times are also redacted from model history; the model receives whether a time was provided, not its exact value.
- `ai/brain.py` adds the verified knowledge JSON and sanitized conversation history to each request.
- `tests/test_memory.py` and `tests/test_brain.py` cover session memory, ordered callback intake, preferred-time redaction, callback preference, contact-data redaction, and knowledge injection. All five unit tests, Python compilation, and `git diff --check` passed.

## Voice Turn-Taking Follow-Up

- `ConversationMemory` already retains sanitized user/assistant turns, and `ask_ai(memory)` sends those turns with each request; the earlier concern about each AI request receiving only the latest utterance did not apply to the current code.
- The main loop calls synchronous `speak()` before the next `listen()`, followed by a short release delay. It does not open the microphone while SAPI is speaking. Barge-in is not implemented.
- SpeechRecognition now uses a 1.5-second pause threshold and no phrase-length cap. Its five-second `timeout` only limits waiting for speech to begin; the turn ends after detected silence. This is SpeechRecognition endpointing, not always-on VAD.
- Offline tests verify that the microphone context closes before transcription, utterances have no fixed time cap, and prior conversation turns are passed into the AI request.
