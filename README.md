# JumaAI Voice Assistant

A Windows desktop receptionist prototype using SpeechRecognition, OpenRouter, and Windows SAPI.

## Run

Create a `.env` file in the project root containing:

```text
OPENROUTER_API_KEY=your-openrouter-api-key
```

Install dependencies and run with the project virtual environment:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe main.py
```

## Business behavior

- Edit `data/knowledge.json` to update verified company facts. Keep unknown prices, hours, and availability as `null`; the assistant is instructed not to invent them.
- Conversation history and customer details are held in memory only for the current run. Callback requests are not saved after exit, so the assistant must not promise follow-up.
- During callback intake, the assistant tracks the next missing detail in order: name, phone, service needed, callback preference, and preferred callback time. Email is optional.
- Conversation history is retained for the active run and included in AI requests. Listening waits up to five seconds for speech to start, then ends a turn after 1.5 seconds of detected silence; there is no fixed utterance-length cap. This is phrase endpointing, not always-on voice activity detection or barge-in.
- Contact details are redacted from the conversation history sent to OpenRouter. The current SpeechRecognition `recognize_google` implementation sends captured audio to Google's recognition service.
- Appointment requests are treated as callback requests. There is no calendar integration and the assistant cannot confirm bookings.

Run `.\venv\Scripts\python.exe test_voice.py` to test SAPI voice output separately.
