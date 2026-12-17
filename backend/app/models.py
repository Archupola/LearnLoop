from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey, Index, String, Text, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def fk(target, **kw):
    return mapped_column(ForeignKey(target, ondelete="CASCADE"), index=True, **kw)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(100))
    token_version: Mapped[int] = mapped_column(default=0)
    is_demo: Mapped[bool] = mapped_column(default=False, server_default=false())
    created_at: Mapped[datetime] = mapped_column(default=now)


class UserSettings(Base):
    __tablename__ = "user_settings"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    language: Mapped[str] = mapped_column(String(20), default="python")
    teaching_mode: Mapped[str] = mapped_column(String(20), default="friendly")
    ai_style: Mapped[str] = mapped_column(String(20), default="balanced")
    theme: Mapped[str] = mapped_column(String(10), default="dark")


class Problem(Base):
    __tablename__ = "problems"
    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(80), unique=True)
    title: Mapped[str] = mapped_column(String(120))
    difficulty: Mapped[str] = mapped_column(String(10), index=True)
    category: Mapped[str] = mapped_column(String(60), index=True)
    data: Mapped[dict] = mapped_column(JSON)


class Note(Base):
    __tablename__ = "notes"
    __table_args__ = (UniqueConstraint("user_id", "problem_id", name="uq_note_user_problem"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id")
    problem_id: Mapped[int] = fk("problems.id")
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(default=now)
    updated_at: Mapped[datetime] = mapped_column(default=now)
    problem: Mapped[Problem] = relationship()


class ProblemProgress(Base):
    __tablename__ = "problem_progress"
    __table_args__ = (UniqueConstraint("user_id", "problem_id", name="uq_progress_user_problem"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id")
    problem_id: Mapped[int] = fk("problems.id")
    status: Mapped[str] = mapped_column(String(12), default="not_started")
    code: Mapped[dict] = mapped_column(JSON, default=dict)
    updated_at: Mapped[datetime] = mapped_column(default=now, onupdate=now)


class AIConversation(Base):
    __tablename__ = "ai_conversations"
    __table_args__ = (UniqueConstraint("user_id", "problem_id", "kind", name="uq_conversation"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id")
    problem_id: Mapped[int] = fk("problems.id")
    kind: Mapped[str] = mapped_column(String(10))  # mentor | revision
    hint_level: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(default=now)


class AIMessage(Base):
    __tablename__ = "ai_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    conversation_id: Mapped[int] = fk("ai_conversations.id")
    role: Mapped[str] = mapped_column(String(10))
    action: Mapped[str] = mapped_column(String(20), default="chat")
    content: Mapped[str] = mapped_column(Text)
    is_mock: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=now)


class TeachingSession(Base):
    __tablename__ = "teaching_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = fk("users.id")
    problem_id: Mapped[int] = fk("problems.id")
    mode: Mapped[str] = mapped_column(String(20))
    include_notes: Mapped[bool] = mapped_column(default=True)
    status: Mapped[str] = mapped_column(String(10), default="active")
    created_at: Mapped[datetime] = mapped_column(default=now)
    finished_at: Mapped[datetime | None] = mapped_column(default=None)
    problem: Mapped[Problem] = relationship()


class TeachingMessage(Base):
    __tablename__ = "teaching_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = fk("teaching_sessions.id")
    role: Mapped[str] = mapped_column(String(10))
    content: Mapped[str] = mapped_column(Text)
    is_mock: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=now)


class TeachingAssessment(Base):
    __tablename__ = "teaching_assessments"
    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = fk("teaching_sessions.id")
    readiness: Mapped[str] = mapped_column(String(40))
    data: Mapped[dict] = mapped_column(JSON)
    is_mock: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=now)


class LearningActivity(Base):
    __tablename__ = "learning_activities"
    __table_args__ = (Index("ix_activity_user_time", "user_id", "created_at"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    problem_id: Mapped[int | None] = mapped_column(ForeignKey("problems.id", ondelete="CASCADE"))
    type: Mapped[str] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(default=now)
