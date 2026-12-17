"""AI Coding Mentor and AI Revision, both bound to a problem."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import activity, schemas
from ..db import get_db
from ..models import AIConversation, AIMessage, User
from ..ratelimit import ai_limit
from ..security import current_user
from ..services import ai, prompts
from .auth import settings_for
from .notes import find_note
from .problems import get_problem

router = APIRouter(prefix="/api", tags=["ai"])
HISTORY = 12


def conversation(db, user_id, problem_id, kind) -> AIConversation:
    c = db.scalar(select(AIConversation).where(
        AIConversation.user_id == user_id, AIConversation.problem_id == problem_id, AIConversation.kind == kind))
    if not c:
        c = AIConversation(user_id=user_id, problem_id=problem_id, kind=kind, hint_level=0)
        db.add(c)
        try:
            db.commit()  # commit now: never hold a write lock while waiting for the AI
        except IntegrityError:
            db.rollback()
            return conversation(db, user_id, problem_id, kind)
    return c


def messages(db, conv_id):
    return list(db.scalars(select(AIMessage).where(AIMessage.conversation_id == conv_id).order_by(AIMessage.id)))


def out(m):
    return {"id": m.id, "role": m.role, "action": m.action, "content": m.content, "is_mock": m.is_mock}


def history(db, conv_id):
    return [{"role": m.role, "content": m.content} for m in messages(db, conv_id)[-HISTORY:]]


def store(db, conv, action, user_text, answer, mock):
    db.add(AIMessage(conversation_id=conv.id, role="user", action=action, content=user_text))
    db.flush()
    reply = AIMessage(conversation_id=conv.id, role="assistant", action=action, content=answer, is_mock=mock)
    db.add(reply)
    db.commit()
    return reply


MENTOR_LABELS = {"explain": "Explain this problem", "analyze": "Analyse my code", "optimize": "How can this be optimised?",
                 "alternatives": "Show alternative approaches", "dryrun": "Walk through a dry run",
                 "complexity": "Analyse time and space complexity", "edgecases": "Which edge cases matter?"}


@router.get("/problems/{problem_id}/mentor")
def mentor_history(problem_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    get_problem(db, problem_id)
    c = conversation(db, user.id, problem_id, "mentor")
    db.commit()
    return {"messages": [out(m) for m in messages(db, c.id)], "hint_level": c.hint_level, "mock": ai.is_mock(), "configured": ai.is_configured()}


@router.post("/problems/{problem_id}/mentor", dependencies=[Depends(ai_limit)])
def mentor(problem_id: int, body: schemas.MentorRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = get_problem(db, problem_id)
    if body.action == "chat" and not body.message:
        raise HTTPException(422, "Type a message first.")
    if body.action == "analyze" and not body.code.strip():
        raise HTTPException(422, "Write some code first.")
    c = conversation(db, user.id, p.id, "mentor")
    instruction, extra, level = prompts.ACTIONS.get(body.action, ""), {}, c.hint_level
    label = body.message or MENTOR_LABELS.get(body.action, "")
    if body.action == "hint":
        level = min(3, c.hint_level + 1)
        instruction, extra, label = prompts.HINTS[level], {"level": level}, f"Hint {level}"
    prompt = "\n\n".join(x for x in (
        instruction, body.message,
        f"<learner_code language='{body.language}'>\n{body.code}\n</learner_code>" if body.code.strip() else "") if x)
    kind = "chat" if body.action == "chat" else body.action
    answer, mock = ai.reply(kind, prompts.MENTOR, p, settings_for(db, user).ai_style,
                            history(db, c.id) + [{"role": "user", "content": prompt}], **extra)
    c = conversation(db, user.id, p.id, "mentor")  # AI succeeded; now persist
    c.hint_level = level
    reply = store(db, c, body.action, label, answer, mock)
    return {"reply": out(reply), "user_text": label, "hint_level": c.hint_level}


@router.delete("/problems/{problem_id}/mentor", status_code=204)
def mentor_reset(problem_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = conversation(db, user.id, problem_id, "mentor")
    db.execute(delete(AIMessage).where(AIMessage.conversation_id == c.id))
    c.hint_level = 0
    db.commit()


REVISION_LABELS = {"summarize": "Summarize my notes", "explain": "Explain my notes",
                   "questions": "Generate revision questions", "test": "Test my understanding", "quiz": "Quiz me"}


@router.get("/problems/{problem_id}/revision")
def revision_history(problem_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    get_problem(db, problem_id)
    c = conversation(db, user.id, problem_id, "revision")
    db.commit()
    return {"messages": [out(m) for m in messages(db, c.id)], "mock": ai.is_mock(), "configured": ai.is_configured()}


@router.post("/problems/{problem_id}/revision", dependencies=[Depends(ai_limit)])
def revision(problem_id: int, body: schemas.RevisionRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = get_problem(db, problem_id)
    note = find_note(db, user.id, p.id)
    if not note or not note.content.strip():
        raise HTTPException(400, "Write and save some notes for this problem first.")
    if body.action == "answer" and not body.message:
        raise HTTPException(422, "Type your answer first.")
    c = conversation(db, user.id, p.id, "revision")
    past = history(db, c.id) if body.action == "answer" else []
    notes = f"<learner_notes>\n{note.content}\n</learner_notes>"
    prompt = f"{notes}\n\n{prompts.REVISION_ACTIONS[body.action]}"
    if body.message:
        prompt += f"\n\nLearner's answer: {body.message}"
    answer, mock = ai.reply(body.action, prompts.REVISION, p, settings_for(db, user).ai_style,
                            past + [{"role": "user", "content": prompt}], notes=note.content)
    c = conversation(db, user.id, p.id, "revision")
    activity.log(db, user.id, "revision_session", p.id, throttle_minutes=30)
    reply = store(db, c, body.action, body.message or REVISION_LABELS.get(body.action, ""), answer, mock)
    return {"reply": out(reply), "user_text": body.message or REVISION_LABELS.get(body.action, "")}
