"""Set up (first run), initialise the database, start LearnLoop and open the browser."""
import shutil
import socket
import subprocess
import sys
import time
import webbrowser

from common import BACKEND, FRONTEND, PORT, URL, VENV, VENV_PY, health, node_ok, version_of


class Stop(Exception):
    pass


def step(text):
    print(f"\n>> {text}", flush=True)


def run(command, cwd, problem):
    if subprocess.run([str(c) for c in command], cwd=cwd).returncode:
        raise Stop(problem)


def same(a, b):
    return b.exists() and a.read_bytes() == b.read_bytes()


def setup():
    if sys.version_info < (3, 10):
        raise Stop("Python 3.10 or newer is required: https://www.python.org/downloads/")
    if not node_ok(version_of("node")) or not shutil.which("npm"):
        raise Stop("Node.js 22.12 or newer (with npm) is required: https://nodejs.org")

    works = VENV_PY.exists() and subprocess.run([str(VENV_PY), "-c", "pass"]).returncode == 0
    if not works:
        step("Creating the Python environment (first run only)")
        shutil.rmtree(VENV, ignore_errors=True)
        run([sys.executable, "-m", "venv", VENV], BACKEND, "Could not create the Python environment.")
    requirements, marker = BACKEND / "requirements.txt", VENV / "installed.txt"
    if not same(requirements, marker):
        step("Installing backend dependencies (needs internet)")
        run([VENV_PY, "-m", "pip", "install", "--disable-pip-version-check", "-r", requirements], BACKEND,
            "Installing Python packages failed. Check your internet connection and try again.")
        shutil.copyfile(requirements, marker)

    npm = shutil.which("npm")
    lock, marker = FRONTEND / "package-lock.json", FRONTEND / "node_modules" / "installed-lock.json"
    if not same(lock, marker):
        step("Installing frontend dependencies (needs internet)")
        run([npm, "ci"], FRONTEND, "Installing frontend packages failed. Check your internet connection and try again.")
        shutil.copyfile(lock, marker)

    env = BACKEND / ".env"
    if not env.exists():
        shutil.copyfile(BACKEND / ".env.example", env)
        print("Created backend/.env. Add your GEMINI_API_KEY there to turn on the AI features.")

    step("Building the website")
    run([npm, "run", "build"], FRONTEND, "Building the website failed. See the messages above.")
    step("Preparing the database")
    run([VENV_PY, "-m", "app.seed"], BACKEND, "Database setup failed. Run diagnose.bat for details.")


def port_busy():
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def main():
    browser = "--no-browser" not in sys.argv
    if health():
        print(f"LearnLoop is already running at {URL}")
        if browser:
            webbrowser.open(URL)
        return 0
    if port_busy():
        raise Stop(f"Port {PORT} is used by another program. Close it and try again.")
    setup()
    step("Starting LearnLoop")
    server = subprocess.Popen([str(VENV_PY), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORT)],
                              cwd=BACKEND)
    try:
        for _ in range(120):
            if health():
                break
            if server.poll() is not None:
                raise Stop("The server stopped while starting. See the messages above.")
            time.sleep(0.5)
        else:
            raise Stop("The server did not respond within 60 seconds.")
        print(f"\n  LearnLoop is running: {URL}\n  Keep this window open. Press Ctrl+C to stop.\n", flush=True)
        if browser:
            webbrowser.open(URL)
        return server.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        if server.poll() is None:
            server.terminate()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as e:
        print(f"\nERROR: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        sys.exit(0)
