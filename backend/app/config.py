import os
import secrets
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent


def _load_env():
    f = BASE / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


_load_env()


def _db_url():
    url = os.getenv("DATABASE_URL") or f"sqlite:///{BASE / 'learnloop.db'}"
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix):]
    return url


def _secret():
    """JWT secret from env; otherwise a random one persisted locally (dev only)."""
    if os.getenv("ENVIRONMENT") == "production" and 0 < len(os.getenv("JWT_SECRET", "")) < 32:
        raise RuntimeError("JWT_SECRET must be at least 32 characters in production")
    if os.getenv("JWT_SECRET"):
        return os.environ["JWT_SECRET"]
    if os.getenv("ENVIRONMENT") == "production":
        raise RuntimeError("JWT_SECRET must be set in production")
    f = BASE / ".jwt_secret"
    if not f.exists():
        f.write_text(secrets.token_hex(32))
    return f.read_text().strip()


class Settings:
    database_url = _db_url()
    jwt_secret = _secret()
    jwt_hours = int(os.getenv("JWT_HOURS", "72"))
    ai_mode = os.getenv("AI_MODE", "gemini").strip().lower()  # gemini | mock (development only)
    gemini_api_key = os.getenv("GEMINI_API_KEY", "")
    gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    gemini_timeout = float(os.getenv("GEMINI_TIMEOUT", "45"))

    groq_api_key = os.getenv("GROQ_API_KEY", "")
    groq_model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    groq_timeout = float(os.getenv("GROQ_TIMEOUT", "45"))
    ai_rate_limit = int(os.getenv("AI_RATE_LIMIT", "30"))  # requests per window per user; 0 = off
    ai_rate_window = int(os.getenv("AI_RATE_WINDOW", "60"))  # seconds
    demo_mode = os.getenv("DEMO_MODE", "false" if os.getenv("ENVIRONMENT") == "production" else "true").lower() == "true"
    cors_origins = [o.strip() for o in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
    onlinecompiler_api_key = os.getenv("ONLINECOMPILER_API_KEY", "")

settings = Settings()
