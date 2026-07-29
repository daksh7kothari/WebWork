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

MODEL = "claude-sonnet-4-6"
TIMEOUT_S = 20


def get_client():
    """None whenever the assistant can't run — missing package, missing key, or bad client init.
    Every caller must treat None as "degrade to the manual path", never crash.
    """
    if anthropic is None:
        return None
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None
    try:
        return anthropic.Anthropic(api_key=api_key, timeout=TIMEOUT_S)
    except Exception:
        return None


def _extract_text(response) -> str:
    return "".join(
        getattr(b, "text", "") for b in response.content if getattr(b, "type", None) == "text"
    )


def complete_json(system: str, user: str, max_tokens: int = 600) -> Optional[dict]:
    client = get_client()
    if client is None:
        return None
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
    except Exception:
        return None
    text = _extract_text(response)
    try:
        start = text.index("{")
        end = text.rindex("}") + 1
        return json.loads(text[start:end])
    except (ValueError, json.JSONDecodeError):
        return None


def complete_text(system: str, user: str, max_tokens: int = 400) -> Optional[str]:
    client = get_client()
    if client is None:
        return None
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
    except Exception:
        return None
    text = _extract_text(response).strip()
    return text or None
