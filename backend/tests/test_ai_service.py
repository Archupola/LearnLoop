import httpx
import pytest

from app.config import settings
from app.services import ai


@pytest.fixture
def gemini(monkeypatch):
    """Switch to real-provider mode with the network call replaced."""
    monkeypatch.setattr(settings, "ai_mode", "auto")
    monkeypatch.setattr(settings, "gemini_api_key", "fake-key")
    calls = []

    def use(status=200, text="hello", exc=None):
        def post(url, **kw):
            calls.append((url, kw))
            if exc:
                raise exc
            return httpx.Response(status, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})
        monkeypatch.setattr(ai.httpx, "post", post)
        return calls
    return use


def test_success_sends_problem_and_history(client, auth, gemini):
    calls = gemini()
    client.post("/api/problems/1/mentor", headers=auth, json={"action": "chat", "message": "first"})
    r = client.post("/api/problems/1/mentor", headers=auth, json={"action": "chat", "message": "second", "code": "print(1)"})
    assert r.json()["reply"] == {**r.json()["reply"], "content": "hello", "is_mock": False}
    url, kw = calls[-1]
    assert "fake-key" not in url and kw["headers"]["x-goog-api-key"] == "fake-key"
    assert "Two Sum" in kw["json"]["systemInstruction"]["parts"][0]["text"]
    roles = [c["role"] for c in kw["json"]["contents"]]
    assert roles == ["user", "model", "user"] and "print(1)" in kw["json"]["contents"][-1]["parts"][0]["text"]


@pytest.mark.parametrize("kwargs,expected", [
    ({"status": 429}, 429), ({"status": 500}, 502), ({"status": 403}, 503), ({"status": 404}, 503),
    ({"text": ""}, 502), ({"exc": httpx.ReadTimeout("t")}, 504), ({"exc": httpx.ConnectError("c")}, 502)])
def test_failures_are_clean_and_not_stored(client, auth, gemini, kwargs, expected):
    gemini(**kwargs)
    r = client.post("/api/problems/1/mentor", headers=auth, json={"action": "hint"})
    assert r.status_code == expected and "fake-key" not in r.text
    data = client.get("/api/problems/1/mentor", headers=auth).json()
    assert data["messages"] == [] and data["hint_level"] == 0
    assert client.post("/api/teaching", headers=auth, json={"problem_id": 1}).status_code == expected
    assert client.get("/api/teaching", headers=auth).json() == []


def test_missing_key(client, auth, monkeypatch):
    monkeypatch.setattr(settings, "ai_mode", "gemini")
    assert client.post("/api/problems/1/mentor", headers=auth, json={"action": "explain"}).status_code == 503


def test_assessment_parsing(client, gemini):
    from app.db import SessionLocal
    from app.models import Problem
    with SessionLocal() as db:
        p = db.get(Problem, 1)
    scores = ",".join(f'"{k}": {{"score": 9, "evidence": "the learner said this"}}' for k in ai.SCORE_KEYS)
    gemini(text='```json\n{"scores": {' + scores + '}, "strengths": ["a"]}\n```')
    data, mock = ai.assess(p, "balanced", [{"role": "user", "content": "yes the learner said this"}])
    assert not mock and set(data["scores"].values()) == {5} and data["weaknesses"] == []
    gemini(text="not json")
    with pytest.raises(ai.AIError):
        ai.assess(p, "balanced", [])


def test_readiness_needs_several_answers():
    perfect = dict.fromkeys(ai.SCORE_KEYS, 5)
    assert ai.readiness(perfect, 3) == "Good Understanding"
    assert ai.readiness(perfect, 5) == "Ready to Move Forward"
