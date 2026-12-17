from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import activity, schemas
from ..db import get_db
from ..models import TeachingAssessment, TeachingMessage, TeachingSession, User, now
from ..ratelimit import ai_limit
from ..security import current_user
from ..services import ai, prompts
from .auth import settings_for
from .notes import find_note
from .problems import get_problem

router = APIRouter(prefix="/api/teaching", tags=["teaching"])
MIN_ANSWERS = 3


def owned(db, user, session_id) -> TeachingSession:
    s = db.get(TeachingSession, session_id)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Session not found.")
    return s


def msgs(db, sid):
    return list(db.scalars(select(TeachingMessage).where(TeachingMessage.session_id == sid).order_by(TeachingMessage.id)))


def assessments(db, sid):
    return list(db.scalars(select(TeachingAssessment).where(TeachingAssessment.session_id == sid).order_by(TeachingAssessment.id)))


def out_msg(m):
    return {"id": m.id, "role": m.role, "content": m.content, "is_mock": m.is_mock}


def shown_readiness(a):
    # older databases may hold a level for a mock row; never show it as genuine
    return ai.MOCK_READINESS if a.is_mock else a.readiness


def out_assessment(a):
    return {"id": a.id, "readiness": shown_readiness(a), "is_mock": a.is_mock, "created_at": a.created_at.isoformat() + "Z", **a.data}


def out_session(db, s, full=True):
    data = {"id": s.id, "problem_id": s.problem_id, "title": s.problem.title, "topic": s.problem.category,
            "mode": s.mode, "status": s.status, "configured": ai.is_configured(), "created_at": s.created_at.isoformat() + "Z", "mock": ai.is_mock()}
    found = assessments(db, s.id)
    data["readiness"] = shown_readiness(found[-1]) if found else None
    if full:
        data["messages"] = [out_msg(m) for m in msgs(db, s.id)]
        data["assessment"] = out_assessment(found[-1]) if found else None
    return data


def ask(db, user, s, history):
    """Get the AI learner's next question, with problem and (optionally) note context."""
    intro = "I'm going to teach you this problem."
    note = find_note(db, user.id, s.problem_id) if s.include_notes else None
    if note:
        intro += f"\n\nMy saved notes, for context:\n<learner_notes>\n{note.content}\n</learner_notes>"
    role = prompts.TEACHING + "\n" + prompts.MODES[s.mode]
    return ai.reply("teaching", role, s.problem, settings_for(db, user).ai_style,
                    [{"role": "user", "content": intro}] + history)


@router.get("")
def list_sessions(problem_id: int | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(TeachingSession).where(TeachingSession.user_id == user.id)
    if problem_id:
        q = q.where(TeachingSession.problem_id == problem_id)
    return [out_session(db, s, full=False) for s in db.scalars(q.order_by(TeachingSession.id.desc()))]


@router.post("", status_code=201, dependencies=[Depends(ai_limit)])
def start(body: schemas.TeachingStart, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = get_problem(db, body.problem_id)
    s = TeachingSession(user_id=user.id, problem_id=p.id, problem=p, mode=body.mode, include_notes=body.include_notes)
    opening, mock = ask(db, user, s, [])
    db.add(s)
    db.flush()
    db.add(TeachingMessage(session_id=s.id, role="assistant", content=opening, is_mock=mock))
    activity.log(db, user.id, "teaching_session", p.id)
    db.commit()
    return out_session(db, s)


@router.get("/{session_id}")
def read(session_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return out_session(db, owned(db, user, session_id))


@router.post("/{session_id}/messages", dependencies=[Depends(ai_limit)])
def send(session_id: int, body: schemas.TeachingSend, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = owned(db, user, session_id)
    if s.status != "active":
        raise HTTPException(409, "This session has finished. Start a new one.")
    history = [{"role": m.role, "content": m.content} for m in msgs(db, s.id)[-30:]]
    answer, mock = ask(db, user, s, history + [{"role": "user", "content": body.content}])
    mine = TeachingMessage(session_id=s.id, role="user", content=body.content)
    db.add(mine)
    db.flush()
    theirs = TeachingMessage(session_id=s.id, role="assistant", content=answer, is_mock=mock)
    db.add(theirs)
    db.commit()
    return {"user": out_msg(mine), "reply": out_msg(theirs)}


@router.post("/{session_id}/assessment", status_code=201, dependencies=[Depends(ai_limit)])
def create_assessment(session_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = owned(db, user, session_id)
    history = msgs(db, s.id)
    transcript = [{"role": m.role, "content": m.content} for m in history]
    answers = len(ai.substantive_answers(transcript))
    if answers < MIN_ANSWERS:
        raise HTTPException(400, f"Explain a bit more first: {answers}/{MIN_ANSWERS} substantive answers so far.")
    data, mock = ai.assess(s.problem, settings_for(db, user).ai_style, transcript)
    a = TeachingAssessment(session_id=s.id, readiness=ai.MOCK_READINESS if mock else ai.readiness(data["scores"], answers, data["evidence_messages"]), data=data, is_mock=mock)
    db.add(a)
    activity.log(db, user.id, "assessment", s.problem_id)
    db.commit()
    return out_assessment(a)


@router.post("/{session_id}/finish")
def finish(session_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = owned(db, user, session_id)
    if s.status == "active":
        s.status, s.finished_at = "finished", now()
        db.commit()
    return out_session(db, s)
