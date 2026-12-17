# LearnLoop
Learn. Remember. Explain. Repeat.

## Windows: one click
1. Install Python 3.10+ (tick "Add python.exe to PATH") and Node.js 22.12+.
2. Right-click the ZIP, **Extract All**, open the `LearnLoop` folder.
3. Double-click `start_learnloop.bat`. The first run downloads packages; then the app opens at http://127.0.0.1:8000. Keep the window open; Ctrl+C stops it.

Also: `diagnose.bat` (finds setup problems), `backup_data.bat`, `restore_data.bat`.

**Demo:** "Try the demo" on the sign-in page opens a temporary account with sample notes. It is separate from real accounts and deleted on logout (or after 24 hours, at the next demo start). Set `DEMO_MODE=false` to hide it.

**Backups:** saved in `backend/backups` (they contain your data; keep a copy elsewhere, never share). Close LearnLoop before restoring; your current data is saved first. SQLite only.
Manual commands, inside `backend`: `python -m app.backup create | list | restore <file>`.

The manual steps below are for macOS/Linux or if you prefer two terminals.

## 1. Install these once
- **Python 3.10 or newer** from python.org (on Windows tick "Add Python to PATH").
- **Node.js 22.12 or newer** from nodejs.org.

Unzip the project and open the `LearnLoop` folder. You need two terminal windows.

## 2. Start the backend (terminal 1)
Windows (PowerShell or Command Prompt):

    cd backend
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    copy .env.example .env
    uvicorn app.main:app --reload

macOS / Linux:

    cd backend
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env
    uvicorn app.main:app --reload

Leave it running. Only copy `.env.example` the first time, or you will overwrite your settings.

## 3. Start the website (terminal 2)

    cd frontend
    npm install
    npm run dev

Open http://localhost:5173 and create an account.

One-window alternative: `npm run build` in `frontend`, start the backend, open http://localhost:8000.

## Database
Nothing to do: it is created or upgraded when the backend starts, and the 15 problems are added.
To do it by hand: `python -m app.seed` (inside `backend`, with the environment activated).

**Upgrading from an earlier LearnLoop version:** close the old app, copy `backend/learnloop.db` and `backend/.env` into the new folder. Also copy `backend/.jwt_secret` to stay signed in. Your data is kept.

Developers: after changing `models.py`, run `alembic revision --autogenerate -m "describe change"`, review the new file in `migrations/versions`, restart, and update the version expected in `tests/test_database.py`.

## Turn on the AI (GEMINI_API_KEY)
1. Get a key at https://aistudio.google.com/apikey (check Google's current limits and terms).
2. Open `backend/.env` in Notepad and set `GEMINI_API_KEY=your-key` (the file is created on first start).
3. Close LearnLoop and start it again.
4. To check it, run inside `backend` with the environment activated: `python -m app.check_gemini`.

Without a key, everything works except the AI features, which tell you a key is needed. If a request fails you see an error; mock replies are never substituted.
For development only, `AI_MODE=mock` gives offline placeholders labelled "Mock · not AI".
Notes, code and explanations are sent to Google when you use an AI feature.

## Run all tests

    cd backend
    python -m pytest                 # API, database, AI (mocked), all 15 problems, integration
    cd ../frontend
    npm test
    npm run build
    # optional full browser test, from the LearnLoop folder with the backend environment activated:
    pip install playwright
    playwright install chromium
    python e2e/e2e_test.py           # run `npm run build` first

Java/C++ starter-code checks are skipped if `javac`/`g++` are not installed.
To run backend tests on PostgreSQL set `TEST_DATABASE_URL` to an **empty throwaway database**: its tables are deleted.

## Common errors
| Problem | Fix |
|---|---|
| `python` is not recognised | Reinstall Python with "Add to PATH", or use `py` (Windows) / `python3`. |
| PowerShell blocks `activate` | Run `Set-ExecutionPolicy -Scope Process RemoteSigned`, then activate again. |
| `No module named app` / `uvicorn` not found | Be inside `backend` with the environment activated. |
| "Cannot reach the server" in the website | Start the backend (terminal 1). |
| Port 8000 or 5173 already in use | Close the other terminal running LearnLoop. |
| "did not accept the key" | Copy the key again, with no spaces or quotes. |
| "Model ... is unavailable" | Change `GEMINI_MODEL`, then run the check. |
| "rate limit or quota" | Wait; Google's limit was reached. |
| "Too many AI requests" | LearnLoop's own limit; see `AI_RATE_LIMIT`. |
| No "Speak" button | Use Chrome or Edge; typing always works. |

## Limits
- **Code execution is not supported.** Your code is saved, never run. `app/services/sandbox.py` is only an empty interface for a future isolated sandbox.
- Voice depends on your browser and microphone.
- No email verification or password reset.
- Rate limits are kept in memory per server process and reset on restart.
- Assessments need 3 distinct explanations; each Gemini score must quote something you said. They are study guidance, not certification.

## Deployment (configuration included; never deployed or verified)
- **Database:** Supabase or any PostgreSQL; set `DATABASE_URL`.
- **Backend:** Render with `render.yaml`. Set `GEMINI_API_KEY`, `DATABASE_URL`, `CORS_ORIGINS`.
- **Website:** Vercel or Cloudflare Pages, root `frontend`, build `npm run build`, output `dist`, set `VITE_API_URL`.
- Free hosting may sleep or lose a local SQLite file, so use PostgreSQL online.
