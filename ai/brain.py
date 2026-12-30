import os
from dotenv import load_dotenv
from openai import OpenAI
from ai.prompts import SYSTEM_PROMPT


load_dotenv()


client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1"
)



def ask_ai(message):

    response = client.chat.completions.create(

        model="openai/gpt-4o-mini",

        messages=[

            {
                "role":"system",
                "content": SYSTEM_PROMPT
            },

            {
                "role":"user",
                "content":message
            }

        ],

        max_tokens=500
    )


    return response.choices[0].message.content