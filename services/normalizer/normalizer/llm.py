"""Proveedor de IA para normalizar títulos.

LLM_PROVIDER=anthropic -> Claude (ANTHROPIC_API_KEY). Recomendado: claude-haiku-5-5.
LLM_PROVIDER=gemini    -> Gemini (GEMINI_API_KEY). Tiene capa gratuita.
LLM_MODEL              -> modelo a usar; compara calidad con services/normalizer/eval/evaluate.py
"""
import os
from functools import lru_cache

from normalizer.schema import SYSTEM_PROMPT, ProductAttrs

PROVIDER = os.environ.get("LLM_PROVIDER", "anthropic")
MODEL = os.environ.get("LLM_MODEL", "claude-haiku-5-5")
FALLBACK_MODEL = os.environ.get("LLM_FALLBACK_MODEL", "claude-opus-4-8")


class NormalizationRefused(Exception):
    """El modelo declinó la solicitud; el producto queda para revisión manual."""


# ---------- Claude ----------
@lru_cache
def _claude():
    from anthropic import Anthropic
    return Anthropic()  # lee ANTHROPIC_API_KEY


def _claude_extract(title: str) -> ProductAttrs:
    # Si el modelo declina (stop_reason == "refusal"), se reintenta una vez con
    # LLM_FALLBACK_MODEL. Claude Haiku no tiene fallback del lado del servidor.
    for model in dict.fromkeys([MODEL, FALLBACK_MODEL]):
        response = _claude().messages.parse(
            model=model,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": f"Título: {title}"}],
            output_format=ProductAttrs,
        )
        if response.stop_reason != "refusal" and response.parsed_output is not None:
            return response.parsed_output
    raise NormalizationRefused(title)


# ---------- Gemini ----------
@lru_cache
def _gemini():
    from google import genai
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def _gemini_extract(title: str) -> ProductAttrs:
    from google.genai import types
    response = _gemini().models.generate_content(
        model=MODEL,
        contents=f"Título: {title}",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_schema=ProductAttrs,
        ),
    )
    if response.parsed is None:
        raise NormalizationRefused(title)
    return response.parsed


def extract(title: str) -> ProductAttrs:
    return _gemini_extract(title) if PROVIDER == "gemini" else _claude_extract(title)
