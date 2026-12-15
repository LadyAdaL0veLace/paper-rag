MODEL_NAME = "BAAI/bge-small-en-v1.5"
CHROMA_PATH = "data/chroma"

# LLM settings (Groq's OpenAI-compatible endpoint)
LLM_BASE_URL = "https://api.groq.com/openai/v1"
LLM_MODEL = "openai/gpt-oss-120b"   # placeholder: pick a real one in Step 6

# Retrieval settings
TOP_K = 5
MIN_SIMILARITY = 0.55   # below this best score, answer "I don't know"