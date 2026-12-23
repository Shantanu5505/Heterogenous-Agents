import os
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")


class GeminiModel:
    """Wrapper around the Google GenAI client using GEMINI_API_KEY from .env."""

    def __init__(self, model_name: str | None = None, max_retries: int = 3):
        api_key = os.getenv("GEMINI_API_KEY")

        if not api_key:
            raise ValueError("Gemini API key not found")

        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
        self.max_retries = max_retries

    def generate(self, prompt: str, context: dict[str, Any] | None = None) -> str:
        """Generate text from Gemini with limited retries on transient 503 errors."""
        full_prompt = prompt
        if context and context.get("action"):
            full_prompt = f"Action: {context['action']}\nDetails: {prompt}"

        last_error: Exception | None = None
        for attempt in range(self.max_retries):
            try:
                response = self.client.models.generate_content(
                    model=self.model_name,
                    contents=full_prompt,
                )
                text = getattr(response, "text", None)
                if not text or not str(text).strip():
                    raise RuntimeError("Gemini API returned an empty response")
                return str(text).strip()
            except Exception as exc:
                last_error = exc
                msg = str(exc).upper()
                is_unavailable = "503" in msg or "UNAVAILABLE" in msg
                if is_unavailable and attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise

        if last_error is not None:
            raise last_error
        raise RuntimeError("Gemini generation failed")
