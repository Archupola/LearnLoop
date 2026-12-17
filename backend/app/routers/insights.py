"""Dashboard, progress and history: everything derived from the user's own rows."""
from collections import Counter
from datetime import timedelta

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import activity
from ..db import get_db
from ..models import (LearningActivity, Note, Problem, ProblemProgress, TeachingAssessment,
                      TeachingSession, User, now)
from ..security import current_user

router = APIRouter(prefix="/api", tags=["insights"])


def events(db, rows):
    titles = dict(db.execute(select(Problem.id, Problem.title)).all())
    return [{"id": a.id, "type": a.type, "problem_id": a.problem_id, "title": titles.get(a.problem_id),
             "at": a.created_at.isoformat() + "Z"} for a in rows]


def stats(db: Session, user: User, tz: int):
    """tz = minutes to add to UTC for the learner's local time."""
    offset = timedelta(minutes=max(-840, min(840, tz)))
    days = {(t + offset).date() for t in db.scalars(select(LearningActivity.created_at).where(
        LearningActivity.user_id == user.id, LearningActivity.type != "problem_opened"))}
    current, longest = activity.streaks(days, (now() + offset).date())
    problems = list(db.scalars(select(Problem).order_by(Problem.id)))
    status = dict(db.execute(select(ProblemProgress.problem_id, ProblemProgress.status)
                             .where(ProblemProgress.user_id == user.id)).all())

    def group(key):
        rows = {}
        for p in problems:
            r = rows.setdefault(getattr(p, key), {"name": getattr(p, key), "total": 0, "attempted": 0, "solved": 0})
            r["total"] += 1
            r["attempted"] += status.get(p.id) in ("attempted", "solved")
            r["solved"] += status.get(p.id) == "solved"
        return list(rows.values())

    count = Counter(status.values())
    return {
        "total_problems": len(problems), "attempted": count["attempted"] + count["solved"], "solved": count["solved"],
        "notes": db.scalar(select(func.count()).select_from(Note).where(Note.user_id == user.id)),
        "teaching_sessions": db.scalar(select(func.count()).select_from(TeachingSession).where(TeachingSession.user_id == user.id)),
        "teaching_completed": db.scalar(select(func.count()).select_from(TeachingSession).where(
            TeachingSession.user_id == user.id, TeachingSession.status == "finished")),
        "current_streak": current, "longest_streak": longest,
        "by_category": group("category"), "by_difficulty": group("difficulty"),
    }


def concepts(db, user):
    """Latest assessment per problem decides whether its concepts are strong or need revision."""
    latest = {}
    for a, s in db.execute(select(TeachingAssessment, TeachingSession).join(
            TeachingSession, TeachingAssessment.session_id == TeachingSession.id)
            .where(TeachingSession.user_id == user.id, TeachingAssessment.is_mock.is_(False)).order_by(TeachingAssessment.id)):
        latest[s.problem_id] = (a, s.problem)
    weak, good = [], []
    for a, p in latest.values():
        item = {"problem_id": p.id, "title": p.title, "concepts": p.data["tags"], "readiness": a.readiness,
                "revision": a.data.get("revision", []), "is_mock": a.is_mock}
        (good if a.readiness in ("Good Understanding", "Ready to Move Forward") else weak).append(item)
    return weak, good


@router.get("/dashboard")
def dashboard(x_timezone_offset: int = Header(0), user: User = Depends(current_user), db: Session = Depends(get_db)):
    recent = db.scalars(select(LearningActivity).where(LearningActivity.user_id == user.id)
                        .order_by(LearningActivity.id.desc()).limit(8))
    return {**stats(db, user, x_timezone_offset), "name": user.name, "recent": events(db, recent)}


@router.get("/progress")
def progress(x_timezone_offset: int = Header(0), user: User = Depends(current_user), db: Session = Depends(get_db)):
    weak, good = concepts(db, user)
    return {**stats(db, user, x_timezone_offset), "needs_revision": weak, "good_understanding": good}


@router.get("/history")
def history(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
            user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(LearningActivity).where(LearningActivity.user_id == user.id)
                           .order_by(LearningActivity.id.desc()).offset(offset).limit(limit + 1)))
    return {"events": events(db, rows[:limit]), "has_more": len(rows) > limit}
