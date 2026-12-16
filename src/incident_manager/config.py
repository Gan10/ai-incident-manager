"""Application configuration."""

import os

from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

DEFAULT_MODEL = "gpt-4o-nano"
DEFAULT_TEMPERATURE = 0.0

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
