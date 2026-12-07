"""Proveedores de IA para normalizar títulos. Ambos corren sobre Vertex AI (facturación GCP).

LLM_PROVIDER=claude  -> Claude en Vertex AI (AnthropicVertex)
LLM_PROVIDER=gemini  -> Gemini en Vertex AI (google-genai)
LLM_MODEL            -> modelo a usar; elige con services/normalizer/eval/evaluate.py
"""
import os
from functools import lru_cache

from normalizer.schema import SYSTEM_PROMPT, ProductAttrs

PROJECT = os.environ.get("GCP_PROJECT", "ahorro-pe-dev")
REGION = os.environ.get("VERTEX_REGION", "global")
PROVIDER = os.environ.get("LLM_PROVIDER", "claude")
MODEL = os.environ.get("LLM_MODEL", "claude-opus-5-5")
FALLBACK_MODEL = os.environ.get("LLM_FALLBACK_MODEL", "claude-opus-4-8")


class NormalizationRefused(Exception):
    """El modelo declinó la solicitud; el producto queda para revisión manual."""


# ---------- Claude (Vertex AI) ----------
@lru_cache
def _claude():
    from anthropic import AnthropicVertex
    return AnthropicVertex(project_id=PROJECT, region=REGION)


def _claude_extract(title: str) -> ProductAttrs:
    # Si el modelo principal declina (stop_reason == "refusal"), se reintenta una vez
    # con LLM_FALLBACK_MODEL. En Vertex no hay fallback del lado del servidor.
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


# ---------- Gemini (Vertex AI) ----------
@lru_cache
def _gemini():
    from google import genai
    return genai.Client(vertexai=True, project=PROJECT, location=REGION)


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
