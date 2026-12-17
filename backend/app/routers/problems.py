from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import activity, schemas
from ..db import get_db
from ..models import Note, Problem, ProblemProgress, User
from ..security import current_user

router = APIRouter(prefix="/api/problems", tags=["problems"])


def get_problem(db: Session, problem_id: int) -> Problem:
    p = db.get(Problem, problem_id)
    if not p:
        raise HTTPException(404, "Problem not found.")
    return p


def get_progress(db: Session, user_id: int, problem_id: int) -> ProblemProgress:
    row = db.scalar(select(ProblemProgress).where(
        ProblemProgress.user_id == user_id, ProblemProgress.problem_id == problem_id))
    if not row:
        row = ProblemProgress(user_id=user_id, problem_id=problem_id, status="not_started", code={})
        db.add(row)
    return row


def summary(p: Problem):
    return {"id": p.id, "slug": p.slug, "title": p.title, "difficulty": p.difficulty,
            "category": p.category, "tags": p.data["tags"]}


@router.get("")
def list_problems(user: User = Depends(current_user), db: Session = Depends(get_db)):
    status = dict(db.execute(select(ProblemProgress.problem_id, ProblemProgress.status)
                             .where(ProblemProgress.user_id == user.id)).all())
    noted = set(db.scalars(select(Note.problem_id).where(Note.user_id == user.id)))
    return [{**summary(p), "status": status.get(p.id, "not_started"), "has_note": p.id in noted}
            for p in db.scalars(select(Problem).order_by(Problem.id))]


@router.get("/{problem_id}")
def detail(problem_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = get_problem(db, problem_id)
    prog = get_progress(db, user.id, p.id)
    activity.log(db, user.id, "problem_opened", p.id, throttle_minutes=30)
    db.commit()
    data = {k: v for k, v in p.data.items() if k != "ai_context"}
    return {**data, **summary(p), "status": prog.status, "code": prog.code}


@router.put("/{problem_id}/code")
def save_code(problem_id: int, body: schemas.CodeSave, user: User = Depends(current_user), db: Session = Depends(get_db)):
    get_problem(db, problem_id)
    prog = get_progress(db, user.id, problem_id)
    prog.code = {**(prog.code or {}), body.language: body.code}
    if prog.status == "not_started":
        prog.status = "attempted"
        activity.log(db, user.id, "problem_attempted", problem_id)
    db.commit()
    return {"status": prog.status}


@router.put("/{problem_id}/status")
def set_status(problem_id: int, body: schemas.StatusUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    get_problem(db, problem_id)
    prog = get_progress(db, user.id, problem_id)
    if prog.status != body.status and body.status != "not_started":
        activity.log(db, user.id, f"problem_{body.status}", problem_id)
    prog.status = body.status
    db.commit()
    return {"status": prog.status}
