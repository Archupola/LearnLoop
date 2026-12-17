"""Check Gemini setup: python -m app.check_gemini
Makes up to two real requests. Never prints your key.
Exit code: 0 connected, 1 failed, 2 not configured."""
import sys

import httpx

from .config import settings
from .services import ai


def check() -> int:
    print(f"AI_MODE      : {settings.ai_mode}")
    print(f"GEMINI_MODEL : {settings.gemini_model}")
    print(f"API key      : {'set' if settings.gemini_api_key else 'NOT SET'}")
    print(f"App is using : {'MOCK (not real AI)' if ai.is_mock() else 'Gemini'}")
    if not settings.gemini_api_key:
        print("NOT CONFIGURED: add GEMINI_API_KEY to backend/.env. Nothing was sent to Google.")
        return 2
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}"
    try:
        r = httpx.get(url, headers={"x-goog-api-key": settings.gemini_api_key}, timeout=settings.gemini_timeout)
        if r.status_code == 404:
            print("FAILED: this model is not available. Change GEMINI_MODEL.")
            return 1
        if r.status_code == 200 and "generateContent" not in r.json().get("supportedGenerationMethods", ["generateContent"]):
            print("FAILED: this model does not support generateContent. Change GEMINI_MODEL.")
            return 1
        ai._gemini("Reply with the single word OK.", [{"role": "user", "content": "ping"}], False)
    except ai.AIError as e:
        print(f"FAILED: {e.message}")
        return 1
    except (httpx.HTTPError, ValueError):
        print("FAILED: could not reach Google. Check your internet connection, proxy or firewall.")
        return 1
    print("OK: a real Gemini request succeeded.")
    if ai.is_mock():
        print("Note: AI_MODE=mock, so the app will still use mock replies. Set AI_MODE=gemini.")
    return 0


if __name__ == "__main__":
    sys.exit(check())
