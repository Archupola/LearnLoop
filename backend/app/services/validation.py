"""Checks on real AI replies before they reach the learner."""
import re

MAX_CHARS = 20_000


def _squash(text):
    return " ".join(text.lower().split())


def problem_with(kind: str, text: str, last_user: str = "", level: int | None = None, notes: str = "") -> str | None:
    """Return a correction instruction if the reply breaks the feature's contract, else None."""
    if kind == "hint":
        if "```" in text:
            return "A hint must not contain code."
        if level and level < 3 and len(text) > 1500:
            return "This hint is far too long; give only a short nudge."
    if kind == "explain" and not notes and "```" in text:
        return "Explain the problem without any code or solution."
    if kind == "questions" and text.count("?") < 3:
        return "Return a numbered list of at least three questions."
    if kind == "quiz" and (text.count("?") < 3 or not re.search(r"(?m)^\W*D[).]", text)):
        return "Return three multiple-choice questions, each with options A) to D) on separate lines."
    if kind == "test" and "?" not in text:
        return "Ask exactly one question ending with a question mark."
    if kind == "answer" and not re.match(r"(?i)\W*verdict\W*(correct|partly correct|incorrect)", text):
        return "Start with 'Verdict: Correct', 'Verdict: Partly correct' or 'Verdict: Incorrect'."
    if kind == "teaching" and "?" not in text and not ("[request]" in last_user and "mistake" in last_user.lower()):
        return "Reply as the learner with exactly one follow-up question."
    if kind in ("summarize", "explain") and len(notes) > 120 and _squash(notes) in _squash(text):
        return "Do not copy the notes; rewrite them in your own words."
    return None
