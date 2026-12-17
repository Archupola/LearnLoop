"""Demo accounts: separate, clearly flagged users filled with sample data.
Only rows belonging to users with is_demo=True are ever created or removed here."""
import secrets
from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from .models import LearningActivity, Note, ProblemProgress, User, UserSettings, now
from .security import hash_password

SAMPLE_NOTES = {
    1: "SAMPLE NOTE\nI use a hash map from value to index. For each number I look up the complement first, then store it.\nTime O(n), space O(n).",
    11: "SAMPLE NOTE\nPush opening brackets on a stack. A closing bracket must match the top. Watch for leftovers at the end.",
}
STATUS = {1: "solved", 11: "attempted"}


def purge_old(db: Session):
    db.execute(delete(User).where(User.is_demo.is_(True), User.created_at < now() - timedelta(hours=24)))


def create(db: Session) -> User:
    purge_old(db)
    user = User(name="Demo Learner", email=f"demo-{secrets.token_hex(8)}@demo.example.com",
                password_hash=hash_password(secrets.token_urlsafe(32)), is_demo=True)
    db.add(user)
    db.flush()
    db.add(UserSettings(user_id=user.id))
    for pid, content in SAMPLE_NOTES.items():
        db.add(Note(user_id=user.id, problem_id=pid, content=content))
        db.add(LearningActivity(user_id=user.id, problem_id=pid, type="note_created"))
    for pid, status in STATUS.items():
        db.add(ProblemProgress(user_id=user.id, problem_id=pid, status=status, code={}))
        db.add(LearningActivity(user_id=user.id, problem_id=pid, type=f"problem_{status}"))
    db.commit()
    return user


def is_demo_count(db: Session) -> int:
    return len(db.scalars(select(User.id).where(User.is_demo.is_(True))).all())
