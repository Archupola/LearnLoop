
"""Secure remote code execution through OnlineCompiler.io."""
from dataclasses import dataclass

import httpx

from ..config import settings


@dataclass(frozen=True)
class RunResult:
    stdout: str
    stderr: str
    exit_code: int
    timed_out: bool = False


class SandboxProvider:
    available = True

    COMPILERS = {
        "python": "python-3.14",
        "c": "gcc-15",
        "cpp": "g++-15",
        "java": "openjdk-25",
        "javascript": "nodejs-24",
    }

    def run(
        self,
        language: str,
        code: str,
        stdin: str = "",
        timeout_s: float = 5.0,
    ) -> RunResult:
        if not settings.onlinecompiler_api_key:
            raise RuntimeError("OnlineCompiler API key is not configured.")

        compiler = self.COMPILERS.get(language)
        if not compiler:
            raise ValueError("Unsupported programming language.")

        try:
            response = httpx.post(
                "https://api.onlinecompiler.io/api/run-code-sync/",
                headers={
                    "Authorization": settings.onlinecompiler_api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "compiler": compiler,
                    "code": code,
                    "input": stdin,
                    "time_limit": min(max(timeout_s, 1), 10),
                },
                timeout=40.0,
            )
        except httpx.TimeoutException:
            raise RuntimeError("Code execution service timed out.")
        except httpx.HTTPError:
            raise RuntimeError("Could not reach the code execution service.")

        if response.status_code == 401:
            raise RuntimeError("OnlineCompiler API key is invalid.")
        if response.status_code == 429:
            raise RuntimeError("Execution limit reached. Please try again later.")
        if response.status_code >= 500:
            raise RuntimeError("Code execution service is temporarily unavailable.")
        if response.status_code >= 400:
            raise RuntimeError("Code execution request was rejected.")

        try:
            data = response.json()
            return RunResult(
                stdout=str(data.get("output") or ""),
                stderr=str(data.get("error") or ""),
                exit_code=int(data.get("exit_code", 1)),
                timed_out=int(data.get("exit_code", 1)) == 124,
            )
        except (ValueError, TypeError, AttributeError):
            raise RuntimeError("Invalid response from code execution service.")


provider = SandboxProvider()
