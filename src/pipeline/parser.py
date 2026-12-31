from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from src.pipeline.models import PROHIBITED_WORDS, CanineObservation

# Pattern to find prohibited words as full words, case-insensitive
PROHIBITED_PATTERN = re.compile(rf"\b({'|'.join(PROHIBITED_WORDS)})\b", re.IGNORECASE)

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash"
DETERMINISTIC_TEMPERATURE = 0.0
GEMINI_API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

SYSTEM_EXTRACTION_PROMPT = (
    "Extract canine behavioral and physiological telemetry strictly as JSON "
    "conforming to the provided CanineObservation schema. Record only physical "
    "motor acts and objective clinical measurements; omit subjective or "
    "anthropomorphic interpretations."
)

_FENCE_PATTERN = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def de_bias_text(text: str) -> str:
    """Actively delete subjective, anthropomorphic terms from raw notes."""
    if not text:
        return text
    cleaned = PROHIBITED_PATTERN.sub("", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def clean_payload_notes(data: dict[str, Any]) -> dict[str, Any]:
    """Recursively clean all free-text fields in the observation payload."""
    cleaned = dict(data)

    for key in ["context_session", "Context/Session", "context"]:
        if key in cleaned and isinstance(cleaned[key], str):
            cleaned[key] = de_bias_text(cleaned[key])

    if "behaviors" in cleaned and isinstance(cleaned["behaviors"], list):
        cleaned_behaviors: list[Any] = []
        for beh in cleaned["behaviors"]:
            if isinstance(beh, dict):
                beh_copy = dict(beh)
                for note_key in ["additional_notes", "Additional_Notes"]:
                    if note_key in beh_copy and isinstance(beh_copy[note_key], str):
                        beh_copy[note_key] = de_bias_text(beh_copy[note_key])
                cleaned_behaviors.append(beh_copy)
            else:
                cleaned_behaviors.append(beh)
        cleaned["behaviors"] = cleaned_behaviors

    return cleaned


def normalize_incident(data: dict[str, Any]) -> CanineObservation:
    """Validate and normalize an incoming payload against CanineObservation.

    Subjective terms are actively removed during parsing.
    """
    cleaned_data = clean_payload_notes(data)
    return CanineObservation(**cleaned_data)


def build_gemini_generation_config(
    temperature: float = DETERMINISTIC_TEMPERATURE,
) -> dict[str, Any]:
    """Return a Google AI Studio generationConfig locked to 0.0 and JSON Schema."""
    if temperature != DETERMINISTIC_TEMPERATURE:
        raise ValueError(
            "temperature must be strictly 0.0 for deterministic schema extraction."
        )
    return {
        "temperature": DETERMINISTIC_TEMPERATURE,
        "responseMimeType": "application/json",
        "responseJsonSchema": CanineObservation.model_json_schema(),
    }


def build_gemini_request_payload(
    raw_notes: str,
    *,
    temperature: float = DETERMINISTIC_TEMPERATURE,
) -> dict[str, Any]:
    """Build a deterministic Google AI Studio generateContent request payload."""
    if not raw_notes or not raw_notes.strip():
        raise ValueError("raw_notes must not be empty.")
    return {
        "systemInstruction": {
            "parts": [{"text": SYSTEM_EXTRACTION_PROMPT}],
        },
        "contents": [
            {
                "role": "user",
                "parts": [{"text": raw_notes.strip()}],
            }
        ],
        "generationConfig": build_gemini_generation_config(temperature=temperature),
    }


def _extract_response_text(response_payload: str | dict[str, Any]) -> str:
    """Extract raw JSON text from a string or Google AI Studio envelope."""
    if isinstance(response_payload, str):
        return response_payload.strip()

    if not isinstance(response_payload, dict):
        raise ValueError("Gemini response payload must be a JSON string or dict.")

    candidates = response_payload.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("Gemini response missing non-empty 'candidates' list.")

    content = candidates[0].get("content")
    if not isinstance(content, dict):
        raise ValueError("Gemini candidate missing 'content' object.")

    parts = content.get("parts")
    if not isinstance(parts, list) or not parts:
        raise ValueError("Gemini candidate missing non-empty 'parts' list.")

    text = parts[0].get("text")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Gemini response part missing non-empty 'text'.")
    return text.strip()


def parse_gemini_response(
    response_payload: str | dict[str, Any],
) -> CanineObservation:
    """Parse, de-bias, and validate a Gemini response into CanineObservation."""
    raw_text = _extract_response_text(response_payload)
    stripped = _FENCE_PATTERN.sub("", raw_text).strip()
    try:
        parsed = json.loads(stripped)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Malformed JSON in Gemini response: {exc}") from exc

    if not isinstance(parsed, dict):
        raise ValueError("Parsed Gemini JSON payload must be an object.")

    return normalize_incident(parsed)


def _post_gemini_json(
    url: str,
    payload: dict[str, Any],
    api_key: str,
    timeout_s: float,
) -> dict[str, Any]:
    """Send a JSON POST request to the Gemini REST API using Python stdlib."""
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url=url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw_resp = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Gemini API HTTP {exc.code}: {err_body[:300]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Gemini API connection error: {exc.reason}") from exc

    decoded = json.loads(raw_resp)
    if not isinstance(decoded, dict):
        raise ValueError("Gemini API response must be a JSON object.")
    return decoded


def extract_observation_with_gemini(
    raw_notes: str,
    *,
    api_key: str | None = None,
    model: str = DEFAULT_GEMINI_MODEL,
    timeout_s: float = 30.0,
    transport: Callable[[str, dict[str, Any], float], dict[str, Any]] | None = None,
) -> CanineObservation:
    """Invoke Gemini at temperature=0.0 with JSON schema binding."""
    request_payload = build_gemini_request_payload(
        raw_notes, temperature=DETERMINISTIC_TEMPERATURE
    )
    url = f"{GEMINI_API_BASE_URL}/{model}:generateContent"

    if transport is not None:
        response_envelope = transport(url, request_payload, timeout_s)
    else:
        resolved_key = (
            api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        )
        if not resolved_key:
            raise ValueError(
                "Missing Gemini API key: provide api_key or set GEMINI_API_KEY."
            )
        response_envelope = _post_gemini_json(
            url, request_payload, resolved_key, timeout_s
        )

    return parse_gemini_response(response_envelope)
