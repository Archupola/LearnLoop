"""Shared helpers for the launcher and diagnostics (standard library only)."""
import json
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
VENV = BACKEND / ".venv"
VENV_PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
PORT = int(os.getenv("LEARNLOOP_PORT", "8000"))
URL = f"http://127.0.0.1:{PORT}"


def version_of(command):
    """(major, minor) of `node` or `npm`, or None if missing/broken."""
    exe = shutil.which(command)
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=60).stdout
        major, minor = out.strip().lstrip("v").split(".")[:2]
        return int(major), int(minor)
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def node_ok(v):
    return bool(v) and ((v[0] == 20 and v[1] >= 19) or (v[0] == 22 and v[1] >= 12) or v[0] >= 23)


def health():
    """Health of a running LearnLoop, else None."""
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        data = json.load(opener.open(URL + "/api/health", timeout=2))
        return data if data.get("app") == "learnloop" else None
    except (OSError, ValueError, AttributeError):
        return None
