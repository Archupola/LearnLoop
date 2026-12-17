from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

Language = Literal["python", "java", "cpp", "javascript"]
Mode = Literal["friendly", "beginner", "interviewer", "challenge"]
Style = Literal["concise", "balanced", "detailed"]


class Strip(BaseModel):
    model_config = {"str_strip_whitespace": True}


def _pw(v: str) -> str:
    if len(v.encode()) > 72:
        raise ValueError("Password must be at most 72 bytes")
    return v


class Register(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)
    _check = field_validator("password")(_pw)

    @field_validator("name")
    def name_not_blank(cls, v):
        if not v.strip():
            raise ValueError("Name is required")
        return v.strip()


class Login(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class ProfileUpdate(Strip):
    name: str | None = Field(None, min_length=1, max_length=100)
    email: EmailStr | None = None
    language: Language | None = None
    teaching_mode: Mode | None = None
    ai_style: Style | None = None
    theme: Literal["light", "dark"] | None = None


class CodeSave(BaseModel):
    language: Language
    code: str = Field(max_length=50_000)


class StatusUpdate(BaseModel):
    status: Literal["not_started", "attempted", "solved"]


class NoteSave(BaseModel):
    content: str = Field(max_length=50_000)


class MentorRequest(Strip):
    action: Literal["chat", "explain", "hint", "analyze", "optimize", "alternatives", "dryrun", "complexity", "edgecases"]
    message: str = Field("", max_length=4000)
    code: str = Field("", max_length=50_000)
    language: Language = "python"


class RevisionRequest(Strip):
    action: Literal["summarize", "explain", "questions", "quiz", "test", "answer"]
    message: str = Field("", max_length=4000)


class TeachingStart(BaseModel):
    problem_id: int
    mode: Mode = "friendly"
    include_notes: bool = True


class TeachingSend(Strip):
    content: str = Field(min_length=1, max_length=4000)
