"""
The Wealth Project - External LLM Client Adapter (Gemini / OpenAI)
Parent Legal Entity: J Qube Innovations Private Limited
Loads credentials from environment / .env and returns structured JSON for Tab 4B.
"""

import json
import logging
import os
import re
from typing import Any, Callable, Dict, Optional

import httpx
from dotenv import load_dotenv

logger = logging.getLogger("twp.llm_client")

# Load root .env if present without overriding already-exported env vars
load_dotenv(override=False)


def _extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Extracts a JSON object cleanly even if wrapped in markdown fences."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)


def has_configured_llm_key() -> bool:
    """Returns True when GEMINI_API_KEY or OPENAI_API_KEY is available."""
    load_dotenv(override=False)
    return bool(os.getenv("GEMINI_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip())


DEFAULT_GEMINI_MODELS = ("gemini-3.8-flash", "gemini-flash-latest")


def call_gemini_json(
    system_prompt: str,
    user_payload: str,
    api_key: str,
    model: Optional[str] = None,
    timeout_seconds: float = 5.0,
) -> Dict[str, Any]:
    """Invokes Google Gemini generateContent API in strict JSON mode using header auth."""
    env_model = os.getenv("LLM_MODEL", "").strip()
    candidate_models = [model] if model else ([env_model] if env_model else list(DEFAULT_GEMINI_MODELS))
    headers = {
        "x-goog-api-key": api_key,
        "Content-Type": "application/json",
    }
    body = {
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_payload}]}],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }

    last_error: Optional[Exception] = None
    data: Optional[Dict[str, Any]] = None
    with httpx.Client(timeout=timeout_seconds) as client:
        for target_model in candidate_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{target_model}:generateContent"
            try:
                resp = client.post(url, headers=headers, json=body)
                if resp.status_code in (404, 429, 503) and len(candidate_models) > 1:
                    last_error = httpx.HTTPStatusError(
                        f"Gemini model '{target_model}' returned HTTP {resp.status_code}",
                        request=resp.request,
                        response=resp,
                    )
                    continue
                resp.raise_for_status()
                data = resp.json()
                break
            except httpx.HTTPError as exc:
                last_error = exc
                if len(candidate_models) > 1:
                    continue
                raise

    if data is None:
        raise last_error or ValueError("All Gemini candidate models failed.")

    candidates = data.get("candidates") or []
    if not candidates:
        raise ValueError("Gemini API returned no candidates.")
    parts = candidates[0].get("content", {}).get("parts") or []
    text = "".join(part.get("text", "") for part in parts)
    if not text.strip():
        raise ValueError("Gemini API returned empty content.")
    return _extract_json_object(text)


def call_openai_json(
    system_prompt: str,
    user_payload: str,
    api_key: str,
    model: Optional[str] = None,
    timeout_seconds: float = 12.0,
) -> Dict[str, Any]:
    """Invokes OpenAI-compatible Chat Completions API in JSON object mode."""
    target_model = model or os.getenv("LLM_MODEL", "gpt-4o-mini")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    body = {
        "model": target_model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_payload},
        ],
    }
    with httpx.Client(timeout=timeout_seconds) as client:
        resp = client.post(url, headers=headers, json=body)
        resp.raise_for_status()
        data = resp.json()

    choices = data.get("choices") or []
    if not choices:
        raise ValueError("OpenAI API returned no choices.")
    text = choices[0].get("message", {}).get("content", "")
    if not text.strip():
        raise ValueError("OpenAI API returned empty content.")
    return _extract_json_object(text)


def build_env_llm_client() -> Callable[[str, str], Optional[Dict[str, Any]]]:
    """
    Returns an LLM client callable that dynamically checks .env / environment
    for GEMINI_API_KEY or OPENAI_API_KEY. Returns None when no key is configured
    so the orchestrator seamlessly uses deterministic catalog scoring.
    """
    def _invoke(system_prompt: str, user_payload: str) -> Optional[Dict[str, Any]]:
        if "PYTEST_CURRENT_TEST" in os.environ and os.getenv("ALLOW_LLM_IN_PYTEST", "").lower() != "true":
            return None
        load_dotenv(override=False)
        provider = os.getenv("LLM_PROVIDER", "auto").strip().lower()
        gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
        openai_key = os.getenv("OPENAI_API_KEY", "").strip()

        if provider == "openai" and openai_key:
            return call_openai_json(system_prompt, user_payload, openai_key)
        if provider == "gemini" and gemini_key:
            return call_gemini_json(system_prompt, user_payload, gemini_key)
        if provider == "auto":
            if gemini_key:
                return call_gemini_json(system_prompt, user_payload, gemini_key)
            if openai_key:
                return call_openai_json(system_prompt, user_payload, openai_key)
        return None

    return _invoke
