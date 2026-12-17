"""Reusable AI layer: real Gemini calls, or a clearly labelled offline mock."""
import json
import re

import httpx

from ..config import settings
from . import mock, prompts, validation

SCORE_KEYS = ["conceptual", "approach", "optimization", "time_complexity",
              "space_complexity", "edge_cases", "clarity"]


class AIError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.message, self.status = message, status


def is_mock() -> bool:
    return settings.ai_mode == "mock"  # never chosen silently


def is_configured() -> bool:
    return is_mock() or bool(settings.gemini_api_key or settings.groq_api_key)


def problem_context(p) -> str:
    d = p.data
    lines = [f"{p.title} ({p.difficulty}, {p.category})", d["statement"],
             "Constraints: " + "; ".join(d["constraints"]),
             "Examples: " + " | ".join(f"{e['input']} -> {e['output']}" for e in d["examples"]),
             "Edge cases: " + "; ".join(d["edge_cases"]),
             "Reference approaches (for your guidance, do not dump them): " + " | ".join(
                 f"{a['name']}: {a['idea']} time {a['time']}, space {a['space']}" for a in d["approaches"]),
             "Focus: " + d["ai_context"]]
    return "\n".join(lines)


def system_prompt(role: str, problem, style: str) -> str:
    return prompts.BASE.format(style=prompts.STYLES[style], problem=problem_context(problem)) + "\n\n" + role


def _merge(messages):
    """Gemini expects a user-first, alternating history."""
    out = []
    for m in messages:
        role = "model" if m["role"] == "assistant" else "user"
        if out and out[-1]["role"] == role:
            out[-1]["parts"][0]["text"] += "\n\n" + m["content"]
        else:
            out.append({"role": role, "parts": [{"text": m["content"]}]})
    if not out or out[0]["role"] != "user":
        out.insert(0, {"role": "user", "parts": [{"text": "Let's begin."}]})
    return out


def _gemini(system: str, messages: list[dict], as_json: bool) -> str:
    if not settings.gemini_api_key:
        raise AIError("Gemini API key is not configured.", 503)

    body = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": _merge(messages),
    }
    if as_json:
        body["generationConfig"] = {"responseMimeType": "application/json"}

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent"
    )

    try:
        r = httpx.post(
            url,
            json=body,
            headers={"x-goog-api-key": settings.gemini_api_key},
            timeout=settings.gemini_timeout,
        )
    except httpx.TimeoutException:
        raise AIError("Gemini timed out.", 504)
    except httpx.HTTPError:
        raise AIError("Could not reach Gemini.", 502)

    if r.status_code >= 300:
        raise AIError(f"Gemini request failed with status {r.status_code}.", r.status_code)

    try:
        parts = r.json()["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts if not p.get("thought")).strip()
    except (KeyError, IndexError, ValueError, TypeError, AttributeError):
        text = ""

    if not text:
        raise AIError("Gemini returned an empty response.", 502)

    return text.replace(settings.gemini_api_key, "[redacted]")


def _groq(system: str, messages: list[dict], as_json: bool) -> str:
    if not settings.groq_api_key:
        raise AIError("Groq API key is not configured.", 503)

    body = {
        "model": settings.groq_model,
        "messages": [{"role": "system", "content": system}] + [
            {"role": m["role"], "content": m["content"]} for m in messages
        ],
        "temperature": 0.3,
    }
    if as_json:
        body["response_format"] = {"type": "json_object"}

    try:
        r = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            json=body,
            headers={
                "Authorization": f"Bearer {settings.groq_api_key}",
                "Content-Type": "application/json",
            },
            timeout=settings.groq_timeout,
        )
    except httpx.TimeoutException:
        raise AIError("Groq timed out.", 504)
    except httpx.HTTPError:
        raise AIError("Could not reach Groq.", 502)

    if r.status_code >= 300:
        raise AIError(f"Groq request failed with status {r.status_code}.", r.status_code)

    try:
        text = r.json()["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, ValueError, TypeError, AttributeError):
        text = ""

    if not text:
        raise AIError("Groq returned an empty response.", 502)

    return text.replace(settings.groq_api_key, "[redacted]")


def _ai_request(system: str, messages: list[dict], as_json: bool) -> str:
    """Try Gemini first, then Groq if Gemini is unavailable."""
    providers = []
    if settings.gemini_api_key:
        providers.append(("Gemini", _gemini))
    if settings.groq_api_key:
        providers.append(("Groq", _groq))

    if not providers:
        raise AIError("No AI provider is configured. Add Gemini or Groq API keys.", 503)

    errors = []
    for name, provider in providers:
        try:
            return provider(system, messages, as_json)
        except AIError as exc:
            errors.append(f"{name}: {exc.message}")

    raise AIError("All configured AI providers failed. " + " | ".join(errors), 503)



def reply(kind: str, role: str, problem, style: str, messages: list[dict], **extra) -> tuple[str, bool]:
    if is_mock():
        return mock.reply(kind, problem, messages, extra), True
    system = system_prompt(role, problem, style)
    last = next((m["content"] for m in reversed(messages) if m["role"] == "user"), "")
    correction = ""
    for _ in range(2):  # one corrective retry, never a switch to mock
        text = _ai_request(system + correction, messages, False)[:validation.MAX_CHARS]
        issue = validation.problem_with(kind, text, last, extra.get("level"), extra.get("notes", ""))
        if not issue:
            return text, False
        correction = f"\n\nYour previous reply was rejected. {issue}"
    raise AIError("The AI gave an unusable answer twice. Please try again.")


MOCK_READINESS = "Not evaluated (mock demo)"
LABELS = {"conceptual": "conceptual understanding", "approach": "approach", "optimization": "optimisation reasoning",
          "time_complexity": "time complexity", "space_complexity": "space complexity", "edge_cases": "edge cases",
          "clarity": "explanation clarity"}


def substantive_answers(messages: list[dict]) -> list[str]:
    """Distinct explanations only: no button requests, one-liners, repeats or "I don't know"."""
    seen = {}
    for m in messages:
        text = " ".join(m["content"].split())
        if (m["role"] == "user" and not text.startswith("[request]") and len(text.split()) >= 4
                and not re.match(r"(?i)^(sorry,? )?(i (really )?(do ?n[o']t|dont) (know|understand)|i am not sure|i'm not sure|idk|no idea|not sure)\b", text)):
            seen.setdefault(text.lower(), text)
    return list(seen.values())


def _mock_assessment(problem, messages):
    text = " ".join(substantive_answers(messages)).lower()
    terms = {"conceptual": problem.data["tags"], "approach": problem.data["tags"] + ["i use", "approach"],
             "optimization": ["brute", "faster", "optimi", "instead"], "time_complexity": ["o(", "time complexity"],
             "space_complexity": ["space", "memory"], "edge_cases": ["empty", "duplicate", "edge", "negative", "single", "zero"],
             "clarity": ["because", "so that", "therefore"]}
    scores = {k: int(any(t.lower() in text for t in v)) for k, v in terms.items()}  # 1 = keyword seen
    missing = [LABELS[k] for k, v in scores.items() if not v]
    return {"scores": scores,
            "strengths": [f"Keyword found for {LABELS[k]}" for k, v in scores.items() if v],
            "weaknesses": [f"No keyword found for {m}" for m in missing],
            "revision": [f"Explain the {m}" for m in missing] + problem.data["edge_cases"][:1]}


def _norm(text: str) -> str:
    return " ".join(re.sub(r"[\"'`“”‘’]", "", text.lower()).split()).strip(" .…")


def _clean(raw: dict, answers: list[str]) -> dict:
    """Keep a score only if the model quotes something the learner really said."""
    scores, evidence, used, unproven = {}, {}, set(), []
    learner = [_norm(a) for a in answers]
    for k in SCORE_KEYS:
        item = raw["scores"][k]
        item = item if isinstance(item, dict) else {"score": item}
        score = max(0, min(5, int(round(float(item["score"])))))
        quote = _norm(str(item.get("evidence") or ""))
        hits = [i for i, a in enumerate(learner) if len(quote) >= 4 and quote in a]
        if hits:
            used.add(hits[0])
            evidence[k] = str(item["evidence"])[:300]
        else:
            score = min(score, 1)
        scores[k] = score
        if score <= 1:
            unproven.append(LABELS[k])
    lists = {k: [str(x)[:500] for x in raw.get(k) or []][:6] for k in ("strengths", "weaknesses", "revision")}
    mistakes = []
    for m in (raw.get("mistakes") or [])[:6]:
        said, fix = str(m.get("said", "")), str(m.get("correction", ""))
        # only report a "mistake" the learner actually said
        if fix and len(_norm(said)) >= 4 and any(_norm(said) in a for a in learner):
            mistakes.append({"said": said[:300], "correction": fix[:500]})
    if unproven:
        lists["weaknesses"].append("Not yet demonstrated: " + ", ".join(unproven))
        if not lists["revision"]:
            lists["revision"] = [f"Revise and explain: {u}" for u in unproven][:6]
    return {"scores": scores, "mistakes": mistakes, "evidence": evidence, "evidence_messages": len(used), **lists}


def readiness(scores: dict, answers: int, evidence_messages: int | None = None) -> str:
    avg = sum(scores.values()) / len(scores)
    spread = answers if evidence_messages is None else evidence_messages
    if avg >= 4.2 and answers >= 5 and spread >= 3 and min(scores.values()) >= 3:
        return "Ready to Move Forward"
    if avg >= 3.3 and answers >= 3 and spread >= 2 and min(scores.values()) >= 1:
        return "Good Understanding"
    if avg >= 2:
        return "Developing Understanding"
    return "Needs More Practice"


def assess(problem, style: str, messages: list[dict]) -> tuple[dict, bool]:
    if is_mock():
        return _mock_assessment(problem, messages), True
    transcript = "\n".join(f"{'Teacher(learner)' if m['role'] == 'user' else 'AI student'}: {m['content']}" for m in messages)
    system = system_prompt(prompts.ASSESSMENT, problem, style)
    request = [{"role": "user", "content": "Assess this transcript:\n" + transcript}]
    for _ in range(2):
        text = _ai_request(system, request, True)
        try:
            raw = json.loads(re.sub(r"^```(?:json)?|```$", "", text.strip()))
            return _clean(raw, substantive_answers(messages)), False
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError):
            system += "\n\nYour previous reply was not valid. Return only the JSON object in the exact shape given."
    raise AIError("The AI returned an unreadable assessment. Please try again.")
