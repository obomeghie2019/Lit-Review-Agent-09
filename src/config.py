"""
Central configuration for the Literature Review Agent.
"""
import os
from dotenv import load_dotenv

# Loads a `.env` file from the project root if one exists. This means keys
# only need to be set ONCE, in a file, instead of `export`ed fresh in every
# new terminal — the #1 recurring cause of "API_KEY is not set" errors when
# uvicorn gets restarted in a different terminal tab/session than the one
# the key was exported in.
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

# --- LLM provider selection ---
# "gemini" or "deepseek". Set via .env or environment variable LLM_PROVIDER.
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "gemini").lower()

# --- Google Gemini API ---
# Get a key at https://aistudio.google.com/apikey
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
# Model id. Google's model lineup has been shifting fast — your key's error messages
# are more current than anything hardcoded here, so if you ever hit a 404 telling you
# a model is deprecated/unavailable, trust that message over this comment and update
# GEMINI_MODEL to whatever it names. To list what's actually available to your key:
#   python -c "from google import genai; c = genai.Client(); [print(m.name) for m in c.models.list() if 'generateContent' in m.supported_actions]"
GEMINI_MODEL = "gemini-3.6-flash"

# --- DeepSeek API ---
# Get a key at https://platform.deepseek.com/api_keys
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"
# "deepseek-chat" is the standard model (no hidden reasoning-token budget
# competing with the answer, unlike deepseek-reasoner) — a good match for
# structured extraction where we want the full output budget on the answer.
DEEPSEEK_MODEL = "deepseek-chat"

# MODEL/API_KEY resolved for whichever provider is active — this is what the
# rest of the codebase (cache keys, error messages) should reference.
if LLM_PROVIDER == "deepseek":
    MODEL = DEEPSEEK_MODEL
    ACTIVE_API_KEY = DEEPSEEK_API_KEY
else:
    MODEL = GEMINI_MODEL
    ACTIVE_API_KEY = GEMINI_API_KEY

# --- Paths ---
PAPERS_DIR = os.path.join(BASE_DIR, "papers")       # drop local PDFs here
CACHE_DIR = os.path.join(BASE_DIR, "cache")          # extracted text + analyses are cached here
OUTPUT_DIR = os.path.join(BASE_DIR, "output")        # final .docx and logs land here

os.makedirs(CACHE_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(PAPERS_DIR, exist_ok=True)

# --- Limits ---
MAX_PAPERS = 50
MIN_EXTRACTED_WORDS = 200   # below this, we treat the PDF as unreadable rather than guess
MAX_CHARS_PER_LLM_CALL = 180_000  # rough safety cap per paper before chunked (map-reduce) summarization kicks in

# --- Behavior ---
# If True, a paper that fails extraction is EXCLUDED from the review rather than
# summarized from title/metadata alone. This is the core anti-fabrication guardrail.
STRICT_NO_FABRICATION = True
