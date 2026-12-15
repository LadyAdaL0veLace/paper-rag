import os

from dotenv import load_dotenv
from openai import OpenAI

from config import LLM_BASE_URL, LLM_MODEL

load_dotenv()
_key = os.getenv("LLM_API_KEY")
if not _key:
    raise SystemExit("LLM_API_KEY not found. Create a .env file in the project root (see .env.example).")

client = OpenAI(api_key=_key, base_url=LLM_BASE_URL)


def ask_llm(system, user):
    resp = client.chat.completions.create(
        model=LLM_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0,       # same question -> same answer, which matters for evaluation
        max_tokens=600,
    )
    return resp.choices[0].message.content.strip()