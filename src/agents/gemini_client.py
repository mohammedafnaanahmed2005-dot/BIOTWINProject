"""Google Gemini API wrapper with structured JSON support and safe fallback."""

from __future__ import annotations

import json
from typing import Optional, Type, TypeVar

from pydantic import BaseModel

from src.config import get_gemini_api_key, get_gemini_model

T = TypeVar("T", bound=BaseModel)


def is_gemini_configured() -> bool:
    """Return True if a non-placeholder Gemini API key is configured."""
    key = get_gemini_api_key()
    return bool(key) and key != "your-gemini-api-key-here"


def generate_structured_json(
    system_instruction: str,
    user_prompt: str,
    response_schema: Type[T],
) -> tuple[Optional[T], Optional[str]]:
    """Call Gemini API and validate output against a Pydantic model.

    Returns (parsed_model, error_message). Never raises raw secrets or stack traces to UI.
    """
    api_key = get_gemini_api_key()
    if not api_key or api_key == "your-gemini-api-key-here":
        return None, "GEMINI_API_KEY is not configured."

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        model_name = get_gemini_model()

        response = client.models.generate_content(
            model=model_name,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=response_schema,
                temperature=0.2,
            ),
        )
        raw_text = (response.text or "").strip()
        if not raw_text:
            return None, "Empty response from Gemini model."
        data = json.loads(raw_text)
        return response_schema.model_validate(data), None
    except Exception as exc:
        # Sanitize error message so API keys are never leaked
        msg = str(exc)
        if api_key and api_key in msg:
            msg = msg.replace(api_key, "[REDACTED]")
        return None, f"Gemini service unavailable: {msg[:180]}"
