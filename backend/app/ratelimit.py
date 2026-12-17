"""Per-user sliding-window limit for AI endpoints (in memory, per server process)."""
import math
import threading
import time
from collections import defaultdict, deque

from fastapi import Depends, HTTPException

from .config import settings
from .models import User
from .security import current_user

HITS: defaultdict = defaultdict(deque)
_lock = threading.Lock()


def ai_limit(user: User = Depends(current_user)):
    if settings.ai_rate_limit <= 0:
        return
    now = time.monotonic()
    with _lock:
        hits = HITS[user.id]
        while hits and now - hits[0] >= settings.ai_rate_window:
            hits.popleft()
        if len(hits) >= settings.ai_rate_limit:
            wait = math.ceil(settings.ai_rate_window - (now - hits[0]))
            raise HTTPException(429, f"Too many AI requests. Try again in {wait} seconds.",
                                headers={"Retry-After": str(wait)})
        hits.append(now)
