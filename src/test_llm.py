from config import LLM_MODEL
from llm import ask_llm, client

print("Models available to your account:")
for m in client.models.list().data:
    print("  ", m.id)

print(f"\nTesting LLM_MODEL = {LLM_MODEL}")
try:
    print(ask_llm("You are concise.", "Reply with the single word: ready"))
except Exception as e:
    print("FAILED:", e)