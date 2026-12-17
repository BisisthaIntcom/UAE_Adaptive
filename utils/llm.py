"""Google Gemini wrapper used by every AI feature in EduReady.

Key lookup order: env GEMINI_API_KEY / GOOGLE_API_KEY, then st.secrets.
Model lookup: env/secret GEMINI_MODEL, then a fallback chain.
Every function returns None on failure so callers can fall back gracefully.
"""
import os
import json
import re

DEFAULT_MODELS = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]
_TIMEOUT_MS = 30000
_last_error = ""


def _secret(name: str) -> str:
    val = os.environ.get(name, "")
    if val:
        return val
    try:
        import streamlit as st
        return str(st.secrets.get(name, "") or "")
    except Exception:
        return ""


def get_api_key() -> str:
    return _secret("GEMINI_API_KEY") or _secret("GOOGLE_API_KEY")


def is_available() -> bool:
    return bool(get_api_key())


def last_error() -> str:
    return _last_error


def _models() -> list:
    custom = _secret("GEMINI_MODEL")
    return ([custom] if custom else []) + [m for m in DEFAULT_MODELS if m != custom]


def _client():
    from google import genai
    from google.genai import types
    return genai.Client(api_key=get_api_key(),
                        http_options=types.HttpOptions(timeout=_TIMEOUT_MS))


def generate(prompt, system: str = "", max_tokens: int = 800, json_mode: bool = False,
             temperature: float = 0.7, images: list | None = None, schema: dict | None = None):
    """Return model text, or None if unavailable/failed.

    images: optional list of (bytes, mime_type) for vision prompts.
    prompt: str, or a list of {"role": "user"|"model", "text": str} for chat.
    """
    global _last_error
    if not is_available():
        _last_error = "No GEMINI_API_KEY configured"
        return None
    try:
        from google.genai import types
        client = _client()
    except Exception as e:  # package missing
        _last_error = f"{type(e).__name__}: {e}"
        return None

    cfg = dict(max_output_tokens=max_tokens, temperature=temperature)
    if system:
        cfg["system_instruction"] = system
    if json_mode or schema:
        cfg["response_mime_type"] = "application/json"
    if schema:
        cfg["response_json_schema"] = schema
    config = types.GenerateContentConfig(**cfg)

    if isinstance(prompt, list):
        contents = [types.Content(role=m["role"], parts=[types.Part(text=m["text"])]) for m in prompt]
    else:
        parts = [types.Part.from_bytes(data=b, mime_type=mt) for b, mt in (images or [])]
        parts.append(types.Part(text=prompt))
        contents = parts

    import time
    errors = []
    for model in _models():
        for attempt in range(2):  # one retry for transient 429/503 spikes
            try:
                resp = client.models.generate_content(model=model, contents=contents, config=config)
                text = (resp.text or "").strip()
                if text:
                    _last_error = ""
                    return text
                errors.append(f"{model}: empty response (finish={getattr(resp.candidates[0], 'finish_reason', '?') if resp.candidates else 'none'})")
                break
            except Exception as e:
                msg = str(e)
                errors.append(f"{model}: {type(e).__name__}: {msg[:120]}")
                if attempt == 0 and any(c in msg for c in ("503", "429", "500", "DEADLINE")):
                    time.sleep(1.5)
                    continue
                break
    _last_error = " | ".join(errors)
    return None


def generate_json(prompt: str, **kw):
    """Return parsed JSON (dict/list) or None."""
    text = generate(prompt, json_mode=True, **kw)  # kw may include schema=
    if not text:
        return None
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    try:
        return json.loads(text)
    except Exception:
        m = re.search(r"[\[{].*[\]}]", text, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                pass
    return None
