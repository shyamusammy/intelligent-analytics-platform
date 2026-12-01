"""Environment-backed settings (read at call time so tests can override them)."""

import os

from dotenv import load_dotenv

from app.core.constants import BusinessBriefConstants


load_dotenv()


def gemini_api_key() -> str | None:
    """Return the Gemini API key, or None when the LLM layer is disabled."""

    return os.getenv("GEMINI_API_KEY") or None


def llm_model() -> str:
    return os.getenv("LLM_MODEL") or BusinessBriefConstants.DEFAULT_MODEL
