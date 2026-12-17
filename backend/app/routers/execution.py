
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..models import User
from ..ratelimit import ai_limit
from ..security import current_user
from ..services import sandbox

router = APIRouter(prefix="/api", tags=["execution"])


class RunRequest(BaseModel):
    language: Literal["python", "c", "cpp", "java", "javascript"]
    code: str = Field(min_length=1, max_length=100_000)
    stdin: str = Field(default="", max_length=100_000)


@router.post("/run")
def run_code(
    body: RunRequest,
    user: User = Depends(current_user),
    _limit: None = Depends(ai_limit),
):
    if not sandbox.provider.available:
        raise HTTPException(503, "Code execution is not configured.")

    try:
        result = sandbox.provider.run(
            language=body.language,
            code=body.code,
            stdin=body.stdin,
            timeout_s=10,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except RuntimeError as exc:
        raise HTTPException(502, str(exc))

    return {
        "stdout": result.stdout,
        "stderr": result.stderr,
        "exit_code": result.exit_code,
        "timed_out": result.timed_out,
    }
