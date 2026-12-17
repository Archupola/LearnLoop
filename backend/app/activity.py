from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import LearningActivity, now


def log(db: Session, user_id: int, type_: str, problem_id: int | None = None, throttle_minutes: int = 0):
    """Add an activity event; repeated events inside the throttle window are skipped."""
    if throttle_minutes:
        recent = db.scalar(select(LearningActivity.id).where(
            LearningActivity.user_id == user_id, LearningActivity.type == type_,
            LearningActivity.problem_id == problem_id,
            LearningActivity.created_at > now() - timedelta(minutes=throttle_minutes)).limit(1))
        if recent:
            return
    db.add(LearningActivity(user_id=user_id, type=type_, problem_id=problem_id))


def streaks(days: set[date], today: date) -> tuple[int, int]:
    longest = run = 0
    previous = None
    for d in sorted(days):
        run = run + 1 if previous and d - previous == timedelta(days=1) else 1
        longest, previous = max(longest, run), d
    current = 0
    d = today if today in days else today - timedelta(days=1)
    while d in days:
        current, d = current + 1, d - timedelta(days=1)
    return current, longest
