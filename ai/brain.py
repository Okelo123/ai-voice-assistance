import json
import os
import threading
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI
from ai.prompts import SYSTEM_PROMPT
from ai.memory import ConversationMemory


load_dotenv()

KNOWLEDGE_PATH = Path(__file__).resolve().parent.parent / "data" / "knowledge.json"
with KNOWLEDGE_PATH.open(encoding="utf-8") as knowledge_file:
    KNOWLEDGE_BASE = json.load(knowledge_file)

if not isinstance(KNOWLEDGE_BASE, dict):
    raise ValueError(f"Knowledge base must be a JSON object: {KNOWLEDGE_PATH}")

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)



def ask_ai(memory: ConversationMemory) -> str | None:
    system_prompt = (
        f"{SYSTEM_PROMPT}\n\n"
        "Verified JumaAI knowledge base (null means unknown):\n"
        f"{json.dumps(KNOWLEDGE_BASE, ensure_ascii=False, indent=2)}"
    )
    messages = memory.model_messages(system_prompt)
    started = time.perf_counter()
    print(
        f"[AI DEBUG] Request sent "
        f"(turns={len(memory.messages)}, thread={threading.get_ident()})"
    )

    response = client.chat.completions.create(
        model="openai/gpt-4o-mini",
        messages=messages,
        max_tokens=500
    )

    answer = response.choices[0].message.content
    print(
        f"[AI DEBUG] Response received "
        f"(response={len(answer or '')} chars, "
        f"elapsed={time.perf_counter() - started:.3f}s)"
    )

    return answer