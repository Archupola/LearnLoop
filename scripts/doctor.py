"""Diagnose a LearnLoop installation. Changes no user data and never prints secrets."""
import shutil
import subprocess
import sys

from common import BACKEND, FRONTEND, URL, VENV_PY, health, node_ok, version_of

failed = False


def report(level, name, detail):
    global failed
    failed |= level == "FAIL"
    print(f"[{level:4}] {name}: {detail}")


PROBE = r"""
from app.config import settings
from app.services import ai
import os
print("INFO|AI|mock mode (not real AI)" if ai.is_mock() else "INFO|AI|Gemini selected, not tested here; run: python -m app.check_gemini" if settings.gemini_api_key else "WARN|AI|not set up: add GEMINI_API_KEY to backend/.env")
print("INFO|Gemini key|" + ("set" if settings.gemini_api_key else "not set"))
print("INFO|Gemini model|" + settings.gemini_model)
production = os.getenv("ENVIRONMENT") == "production"
print(("OK|JWT secret|from settings" if os.getenv("JWT_SECRET") else ("FAIL|JWT secret|JWT_SECRET is required in production" if production else "OK|JWT secret|local file")))
from sqlalchemy import create_engine, inspect, text
url = settings.database_url
try:
    if url.startswith("sqlite:///") and not os.path.exists(url[10:]):
        print("WARN|Database|not created yet (it is created on first start)")
    else:
        with create_engine(url).connect() as c:
            tables = inspect(c).get_table_names()
            count = c.execute(text("select count(*) from problems")).scalar() if "problems" in tables else 0
            healthy = not url.startswith("sqlite") or c.execute(text("PRAGMA integrity_check")).scalar() == "ok"
        print("FAIL|Database|file is damaged; restore a backup" if not healthy else
              f"OK|Database|connected, {count} problems" if count >= 15 else
              f"WARN|Database|connected but only {count} problems; start LearnLoop to set it up")
except Exception as e:
    print(f"FAIL|Database|cannot connect ({type(e).__name__}); check DATABASE_URL")
"""


def main():
    report("OK" if sys.version_info >= (3, 10) else "FAIL", "Python", sys.version.split()[0] + " (3.10+ needed)")
    node, npm = version_of("node"), version_of("npm")
    report("OK" if node_ok(node) else "FAIL", "Node.js", f"{node[0]}.{node[1]}" if node else "not found (22.12+ needed)")
    report("OK" if npm else "FAIL", "npm", f"{npm[0]}.{npm[1]}" if npm else "not found")
    env = (BACKEND / ".env").exists()
    report("OK" if env else "WARN", "Settings file", "backend/.env found" if env else "no backend/.env; defaults are used")
    modules = FRONTEND / "node_modules" / "vite"
    report("OK" if modules.exists() else "WARN", "Frontend packages", "installed" if modules.exists() else "missing; run start_learnloop.bat")
    built = (FRONTEND / "dist" / "index.html").exists()
    report("OK" if built else "WARN", "Website build", "present" if built else "not built yet")

    python = VENV_PY if VENV_PY.exists() else sys.executable
    check = subprocess.run([str(python), "-c", "import fastapi, uvicorn, sqlalchemy, alembic, pydantic, email_validator, jwt, bcrypt, httpx"],
                           capture_output=True)
    report("OK" if check.returncode == 0 else "FAIL", "Backend packages",
           "installed" if check.returncode == 0 else "missing; run start_learnloop.bat")
    if check.returncode == 0:
        probe = subprocess.run([str(python), "-c", PROBE], cwd=BACKEND, capture_output=True, text=True)
        for line in probe.stdout.splitlines():
            if line.count("|") >= 2:
                report(*line.split("|", 2))
        if probe.returncode:
            report("FAIL", "Settings", "could not be loaded; check the values in backend/.env")

    running = health()
    report("OK" if running else "INFO", "Application",
           f"healthy at {URL} (AI: {running['ai_mode']})" if running else "not running (start it with start_learnloop.bat)")
    print("\nProblems found. Fix the FAIL lines above." if failed else "\nNo blocking problems found.")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
