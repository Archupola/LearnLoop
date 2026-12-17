"""The workspace panel and My Notebook both use these rows: one note per user per problem."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import activity, schemas
from ..db import get_db
from ..models import Note, Problem, User, now
from ..security import current_user
from .problems import get_problem

router = APIRouter(prefix="/api", tags=["notes"])


def find_note(db, user_id, problem_id) -> Note | None:
    return db.scalar(select(Note).where(Note.user_id == user_id, Note.problem_id == problem_id))


def out(n: Note):
    return {"id": n.id, "problem_id": n.problem_id, "content": n.content,
            "created_at": n.created_at.isoformat() + "Z", "updated_at": n.updated_at.isoformat() + "Z",
            "title": n.problem.title, "category": n.problem.category, "difficulty": n.problem.difficulty}


@router.get("/notes")
def notebook(search: str = "", category: str = "", user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(Note).join(Problem).where(Note.user_id == user.id)
    if search.strip():
        term = search.strip()[:200]
        q = q.where(or_(Problem.title.icontains(term, autoescape=True),
                        Note.content.icontains(term, autoescape=True)))
    if category:
        q = q.where(Problem.category == category)
    return [out(n) for n in db.scalars(q.order_by(Note.updated_at.desc()))]


@router.get("/problems/{problem_id}/note")
def read(problem_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    get_problem(db, problem_id)
    n = find_note(db, user.id, problem_id)
    return out(n) if n else None


@router.put("/problems/{problem_id}/note")
def save(problem_id: int, body: schemas.NoteSave, user: User = Depends(current_user), db: Session = Depends(get_db)):
    get_problem(db, problem_id)
    n = find_note(db, user.id, problem_id)
    if not n:
        if not body.content.strip():
            return None
        n = Note(user_id=user.id, problem_id=problem_id, content=body.content)
        db.add(n)
        try:
            db.flush()
            activity.log(db, user.id, "note_created", problem_id)
            db.commit()
        except IntegrityError:  # concurrent first save: update the winner
            db.rollback()
            n = find_note(db, user.id, problem_id)
    if n.content != body.content:
        n.content, n.updated_at = body.content, now()
        activity.log(db, user.id, "note_edited", problem_id, throttle_minutes=30)
        db.commit()
    db.refresh(n)
    return out(n)


@router.delete("/problems/{problem_id}/note", status_code=204)
def delete(problem_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    n = find_note(db, user.id, problem_id)
    if not n:
        raise HTTPException(404, "Note not found.")
    db.delete(n)
    activity.log(db, user.id, "note_deleted", problem_id)
    db.commit()
