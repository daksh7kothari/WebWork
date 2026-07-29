import json
import os
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
except ImportError:
    pass

try:
    import anthropic
except ImportError:
    anthropic = None

try:
    import groq
except ImportError:
    groq = None

ANTHROPIC_MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
TIMEOUT_S = 20


def get_client():
    """None whenever the assistant can't run — missing package, missing/blank key,
    unrecognized LLM_PROVIDER, or bad client init. Every caller must treat None as
    "degrade to the manual path", never crash. Returns (provider, client) otherwise.
    """
    provider = os.environ.get("LLM_PROVIDER", "anthropic").strip().lower()

    if provider == "groq":
        if groq is None:
            return None
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key:
            return None
        try:
            return "groq", groq.Groq(api_key=api_key, timeout=TIMEOUT_S)
        except Exception:
            return None

    if provider == "anthropic":
        if anthropic is None:
            return None
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            return None
        try:
            return "anthropic", anthropic.Anthropic(api_key=api_key, timeout=TIMEOUT_S)
        except Exception:
            return None

    return None


def _complete(system: str, user: str, max_tokens: int) -> Optional[str]:
    client_info = get_client()
    if client_info is None:
        return None
    provider, client = client_info
    try:
        if provider == "groq":
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                max_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            )
            return response.choices[0].message.content
        response = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(
            getattr(b, "text", "")
            for b in response.content
            if getattr(b, "type", None) == "text"
        )
    except Exception:
        return None


def complete_json(system: str, user: str, max_tokens: int = 600) -> Optional[dict]:
    text = _complete(system, user, max_tokens)
    if text is None:
        return None
    try:
        start = text.index("{")
        end = text.rindex("}") + 1
        return json.loads(text[start:end])
    except (ValueError, json.JSONDecodeError):
        return None


def complete_text(system: str, user: str, max_tokens: int = 400) -> Optional[str]:
    text = _complete(system, user, max_tokens)
    return text.strip() if text else None
