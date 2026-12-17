from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app import check_gemini
from app.config import settings
from app.db import SessionLocal
from app.models import Problem
from app.problems import PROBLEMS
from app.services import ai, sandbox

from .test_ai_service import gemini  # noqa: F401  (fixture)


def test_token_expiry_and_tampering(client, auth):
    past = datetime.now(timezone.utc) - timedelta(seconds=5)
    for token in (jwt.encode({"sub": "1", "v": 0, "exp": past}, settings.jwt_secret, algorithm="HS256"),
                  jwt.encode({"sub": "1", "v": 0, "exp": past + timedelta(days=1)}, "x" * 40, algorithm="HS256"),
                  jwt.encode({"sub": "1", "v": 0}, settings.jwt_secret, algorithm="HS256")):
        assert client.get("/api/profile", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_validation_errors_do_not_echo_secrets(client):
    r = client.post("/api/auth/register", json={"name": "a", "email": "a@b.co", "password": "SeCrEt1"})
    assert r.status_code == 422 and "SeCrEt1" not in r.text


def test_cors_rejects_unknown_origins(client):
    ok = client.options("/api/health", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    bad = client.options("/api/health", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})
    assert ok.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in bad.headers


def test_ai_rate_limit(client, auth, monkeypatch):
    monkeypatch.setattr(settings, "ai_rate_limit", 2)
    codes = [client.post("/api/problems/1/mentor", headers=auth, json={"action": "explain"}) for _ in range(3)]
    assert [r.status_code for r in codes] == [200, 200, 429] and int(codes[-1].headers["retry-after"]) > 0
    assert client.post("/api/teaching", headers=auth, json={"problem_id": 1}).status_code == 429
    assert client.put("/api/problems/1/note", headers=auth, json={"content": "n"}).status_code == 200
    monkeypatch.setattr(settings, "ai_rate_limit", 0)
    assert client.post("/api/problems/1/mentor", headers=auth, json={"action": "explain"}).status_code == 200


@pytest.mark.parametrize("action,bad,good", [
    ("hint", "```python\nsolution\n```", "Notice the pairs."),
    ("questions", "no questions here", "1. Why? 2. How? 3. When?"),
    ("test", "Here is a statement.", "Why a map?"),
    ("answer", "Looks fine.", "Verdict: Correct\nNext: why?"),
    ("explain-notes", "COPY", "In your own words: a lookup table."),
])
def test_invalid_replies_are_retried_then_rejected(client, auth, monkeypatch, action, bad, good):
    """Prompt regression with mocked Gemini output."""
    monkeypatch.setattr(settings, "ai_mode", "auto")
    monkeypatch.setattr(settings, "gemini_api_key", "fake")
    note = "my long saved note about hashing " * 6
    client.put("/api/problems/1/note", headers=auth, json={"content": note})
    bad = note if bad == "COPY" else bad
    route, body = (("mentor", {"action": "hint"}) if action == "hint"
                   else ("revision", {"action": "explain" if action == "explain-notes" else action, "message": "m"}))
    for replies, status in (([bad, good], 200), ([bad, bad], 502)):
        sent = []

        def post(url, **kw):
            sent.append(kw["json"]["systemInstruction"]["parts"][0]["text"])
            return ai.httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": replies[len(sent) - 1]}]}}]})

        monkeypatch.setattr(ai.httpx, "post", post)
        r = client.post(f"/api/problems/1/{route}", headers=auth, json=body)
        assert r.status_code == status, r.text
        assert len(sent) == 2 and "was rejected" in sent[1] and "MOCK" not in r.text
        if status == 200:
            assert r.json()["reply"]["content"] == good


def test_teaching_reply_must_ask_a_question(client, auth, gemini):
    gemini(text="Great, you have mastered it.")
    assert client.post("/api/teaching", headers=auth, json={"problem_id": 1}).status_code == 502
    assert client.get("/api/teaching", headers=auth).json() == []


def test_key_is_redacted_from_replies(client, auth, gemini):
    gemini(text="your key is fake-key")
    r = client.post("/api/problems/1/mentor", headers=auth, json={"action": "chat", "message": "hi"})
    assert "fake-key" not in r.text and "[redacted]" in r.text


@pytest.mark.parametrize("key,model_status,post_status,code,word", [
    ("", 200, 200, 2, "NOT CONFIGURED"), ("k-123", 200, 200, 0, "OK:"), ("k-123", 404, 200, 1, "not available"),
    ("k-123", 200, 403, 1, "key"), ("k-123", 200, 429, 1, "rate limit"), ("k-123", None, 200, 1, "could not reach")])
def test_connection_check(monkeypatch, capsys, key, model_status, post_status, code, word):
    monkeypatch.setattr(settings, "gemini_api_key", key)
    monkeypatch.setattr(settings, "ai_mode", "auto")

    def get(url, **kw):
        if model_status is None:
            raise ai.httpx.ConnectError("x")
        return ai.httpx.Response(model_status, json={"supportedGenerationMethods": ["generateContent"]})

    monkeypatch.setattr(ai.httpx, "get", get)
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: ai.httpx.Response(
        post_status, json={"candidates": [{"content": {"parts": [{"text": "OK"}]}}]}))
    assert check_gemini.check() == code
    out = capsys.readouterr().out
    assert word in out and "k-123" not in out


def test_code_execution_is_declared_unsupported(client):
    assert client.get("/api/health").json()["code_execution"] is False
    with pytest.raises(NotImplementedError):
        sandbox.provider.run("python", "print(1)")


# expected complexity of the recommended approach, checked independently of the seed file
COMPLEXITY = {
    "two-sum": ("O(n) average", "O(n)"), "contains-duplicate": ("O(n) average", "O(n)"), "valid-anagram": ("O(n)", "O(1)"),
    "group-anagrams": ("O(n * k)", "O(n * k)"), "top-k-frequent-elements": ("O(n)", "O(n)"),
    "product-of-array-except-self": ("O(n)", "O(1)"), "longest-consecutive-sequence": ("O(n) average", "O(n)"),
    "best-time-to-buy-and-sell-stock": ("O(n)", "O(1)"), "maximum-subarray": ("O(n)", "O(1)"), "3sum": ("O(n^2)", "O(1)"),
    "valid-parentheses": ("O(n)", "O(n)"), "binary-search": ("O(log n)", "O(1)"), "reverse-linked-list": ("O(n)", "O(1)"),
    "merge-two-sorted-lists": ("O(m+n)", "O(1)"), "maximum-depth-of-binary-tree": ("O(n)", "O(h)"),
}


@pytest.mark.parametrize("p", PROBLEMS, ids=lambda p: p["slug"])
def test_each_problem_end_to_end(client, auth, p):
    """Metadata, recommended complexity, note link, revision context and teaching questions."""
    from app.services.mock import RECOMMENDED
    best = p["data"]["approaches"][RECOMMENDED.get(p["slug"], -1)]
    time, space = COMPLEXITY[p["slug"]]
    assert best["time"] == time and best["space"].startswith(space), best
    d = client.get(f"/api/problems/{p['id']}", headers=auth).json()
    assert (d["title"], d["difficulty"], d["category"]) == (p["title"], p["difficulty"], p["category"])
    note = client.put(f"/api/problems/{p['id']}/note", headers=auth, json={"content": f"I used a stack for {p['slug']}"}).json()
    assert note["problem_id"] == p["id"] and note["title"] == p["title"]
    r = client.post(f"/api/problems/{p['id']}/revision", headers=auth, json={"action": "summarize"}).json()
    assert p["title"] in r["reply"]["content"]
    s = client.post("/api/teaching", headers=auth, json={"problem_id": p["id"]}).json()
    assert p["title"] in s["messages"][0]["content"] and "?" in s["messages"][0]["content"]
    for text in ("I explain my approach to this task", "The time complexity is linear overall"):
        reply = client.post(f"/api/teaching/{s['id']}/messages", headers=auth, json={"content": text}).json()["reply"]
        assert "?" in reply["content"]
    with SessionLocal() as db:
        assert p["data"]["statement"] in ai.problem_context(db.get(Problem, p["id"]))


def test_no_key_means_a_clear_error_never_mock(client, auth, monkeypatch):
    monkeypatch.setattr(settings, "ai_mode", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "")
    assert client.get("/api/health").json()["ai_mode"] == "gemini"
    assert client.get("/api/problems/1/mentor", headers=auth).json()["configured"] is False
    client.put("/api/problems/1/note", headers=auth, json={"content": "n"})
    for r in (client.post("/api/problems/1/mentor", headers=auth, json={"action": "explain"}),
              client.post("/api/problems/1/revision", headers=auth, json={"action": "quiz"}),
              client.post("/api/teaching", headers=auth, json={"problem_id": 1})):
        assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"] and "MOCK" not in r.text


def test_reported_mistakes_must_be_things_the_learner_said():
    raw = {"scores": {k: 0 for k in ai.SCORE_KEYS},
           "mistakes": [{"said": "lookup is O(n squared)", "correction": "It is O(1) on average."},
                        {"said": "never said this", "correction": "x"}]}
    data = ai._clean(raw, ["I think lookup is O(n squared) in a map"])
    assert [m["said"] for m in data["mistakes"]] == ["lookup is O(n squared)"]
