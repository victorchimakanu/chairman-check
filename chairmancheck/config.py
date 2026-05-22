import os
from pathlib import Path

from dotenv import load_dotenv

_HERE = Path(__file__).resolve().parent.parent
_ROOT = _HERE.parent.parent

load_dotenv(_ROOT / ".env")
load_dotenv(_HERE / ".env", override=False)

API_KEY = os.environ.get("BLACKBOX_API_KEY")
BASE_URL = os.environ.get("BLACKBOX_BASE_URL", "https://api.blackbox.ai")

DEFAULT_CANDIDATES = [
    "blackboxai/anthropic/claude-sonnet-4.6",
    "blackboxai/openai/gpt-5.3-codex",
    "blackboxai/google/gemini-3.1-pro-preview",
]

DEFAULT_CHAIRMAN = "blackboxai/anthropic/claude-opus-4.7"
