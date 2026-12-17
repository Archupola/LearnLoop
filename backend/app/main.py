from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError

from .config import settings
from .db import engine
from .routers import assistant, auth, execution, insights, notes, problems, teaching
from .seed import init_db
from .services import ai, sandbox

DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield


app = FastAPI(title="LearnLoop API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["*"],
                   allow_headers=["Authorization", "Content-Type", "X-Timezone-Offset"])


@app.exception_handler(ai.AIError)
def ai_error(request: Request, exc: ai.AIError):
    return JSONResponse({"detail": exc.message}, status_code=exc.status)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
def invalid(request: Request, exc: RequestValidationError):
    # never echo submitted values (they may contain passwords or tokens)
    return JSONResponse({"detail": [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]},
                        status_code=422)


@app.exception_handler(IntegrityError)
def conflict(request: Request, exc: IntegrityError):
    return JSONResponse({"detail": "That was saved elsewhere at the same time. Please retry."}, status_code=409)


@app.exception_handler(DataError)
def bad_data(request: Request, exc: DataError):
    return JSONResponse({"detail": "The text contains characters that cannot be stored."}, status_code=400)

for r in (auth, problems, notes, assistant, teaching, insights, execution):
    app.include_router(r.router)


@app.get("/api/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:  # report only that it failed, never connection details
        return JSONResponse({"status": "error", "database": "unreachable"}, status_code=503)
    return {"status": "ok", "app": "learnloop", "database": "ok", "ai_mode": "mock" if ai.is_mock() else "gemini",
            "demo_mode": settings.demo_mode, "code_execution": sandbox.provider.available}


@app.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    """Serve the built frontend (if present) so one server can run the whole app."""
    if path.startswith("api/") or not (DIST / "index.html").exists():
        raise HTTPException(404, "Not found")
    f = (DIST / path).resolve()
    return FileResponse(f if f.is_relative_to(DIST) and f.is_file() else DIST / "index.html")
