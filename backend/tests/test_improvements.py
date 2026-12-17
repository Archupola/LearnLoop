import json

import pytest

from app.config import settings
from app.db import SessionLocal
from app.models import Problem, TeachingAssessment
from app.problems import PROBLEMS
from app.services import ai, prompts

from .conftest import register
from .test_ai_service import gemini  # noqa: F401  (fixture)

NOTES = ("I used a hashmap and computed the complement target minus current.\n"
         "Much better than nested loops. Time O(n), space O(n).")


def revise(client, auth, action, pid=1, **extra):
    r = client.post(f"/api/problems/{pid}/revision", headers=auth, json={"action": action, **extra})
    assert r.status_code == 200, r.text
    return r.json()["reply"]


def save(client, auth, text, pid=1):
    assert client.put(f"/api/problems/{pid}/note", headers=auth, json={"content": text}).status_code == 200


def test_mock_summarize_and_explain_differ_and_do_not_copy(client, auth):
    save(client, auth, NOTES)
    summary = revise(client, auth, "summarize")["content"]
    explained = revise(client, auth, "explain")["content"]
    assert summary != explained
    for text in (summary, explained):
        assert "MOCK MODE" in text
        assert not any(line in text for line in NOTES.split("\n"))
    assert "Summary of your Two Sum notes" in summary and "Possible gaps" in summary and "Edge cases" in summary
    assert "Hash map" in summary and "O(n)" in summary
    assert "explained simply" in explained and "key-value pairs" in explained and "doubling the input" in explained
    assert "Heap" not in explained and "Recursion" not in explained  # nothing the notes didn't mention


def test_mock_admits_when_it_recognises_nothing(client, auth):
    save(client, auth, "banana bread recipe")
    assert "nothing it can safely explain" in revise(client, auth, "explain")["content"]
    assert "none recognised" in revise(client, auth, "summarize")["content"]


@pytest.mark.parametrize("problem", PROBLEMS, ids=lambda p: p["slug"])
def test_every_ai_feature_uses_the_selected_problem(client, auth, gemini, problem):
    pid, mine = problem["id"], problem["data"]["statement"]
    calls = gemini(text="Verdict: Correct. 1. Why? 2. How? 3. What?\nD) x")
    save(client, auth, f"note for {problem['slug']}", pid)
    for action in ("chat", "explain", "hint", "hint", "hint", "analyze", "optimize", "alternatives", "dryrun", "complexity", "edgecases"):
        r = client.post(f"/api/problems/{pid}/mentor", headers=auth, json={"action": action, "message": "m", "code": "c"})
        assert r.status_code == 200, r.text
    for action in ("summarize", "explain", "questions", "quiz", "test", "answer"):
        revise(client, auth, action, pid, message="my answer")
    revision_calls = calls[-6:]
    sid = client.post("/api/teaching", headers=auth, json={"problem_id": pid}).json()["id"]
    client.post(f"/api/teaching/{sid}/messages", headers=auth, json={"content": "PREVIOUS-ANSWER here"})
    for _, kw in calls:
        system = kw["json"]["systemInstruction"]["parts"][0]["text"]
        assert mine in system and problem["data"]["ai_context"] in system
        assert not any(p["data"]["statement"] in system for p in PROBLEMS if p["id"] != pid)
    for (_, kw), action in zip(revision_calls, ("summarize", "explain", "questions", "quiz", "test", "answer")):
        sent = kw["json"]["contents"][-1]["parts"][0]["text"]
        assert f"note for {problem['slug']}" in sent and prompts.REVISION_ACTIONS[action] in sent
    assert "PREVIOUS-ANSWER" in calls[-1][1]["json"]["contents"][-1]["parts"][0]["text"]


def test_ai_wait_does_not_lock_the_database(client, auth, monkeypatch):
    seen = []

    def slow_ai(*a, **kw):
        seen.append(client.put("/api/problems/2/note", headers=auth, json={"content": "during AI call"}).status_code)
        return "ok", False

    monkeypatch.setattr(ai, "reply", slow_ai)
    save(client, auth, "n")
    assert client.post("/api/problems/1/mentor", headers=auth, json={"action": "explain"}).status_code == 200
    revise(client, auth, "summarize")
    assert seen == [200, 200]


@pytest.mark.parametrize("status,body,expected,word", [
    (400, '{"error":{"details":[{"reason":"API_KEY_INVALID"}]}}', 503, "key"),
    (400, '{"error":{"message":"bad field"}}', 502, "rejected"),
    (503, "{}", 503, "overloaded"), (200, '{"candidates":[{"content":{"parts":null}}]}', 502, "empty"),
    (200, '{"promptFeedback":{"blockReason":"SAFETY"}}', 502, "empty")])
def test_more_gemini_errors(client, auth, monkeypatch, status, body, expected, word):
    monkeypatch.setattr(settings, "ai_mode", "gemini")
    monkeypatch.setattr(settings, "gemini_api_key", "fake")
    monkeypatch.setattr(ai.httpx, "post", lambda *a, **k: ai.httpx.Response(status, text=body))
    r = client.post("/api/problems/1/mentor", headers=auth, json={"action": "explain"})
    assert r.status_code == expected and word in r.json()["detail"]


def teach(client, auth, texts, pid=1):
    sid = client.post("/api/teaching", headers=auth, json={"problem_id": pid}).json()["id"]
    replies = [client.post(f"/api/teaching/{sid}/messages", headers=auth, json={"content": t}).json()["reply"]["content"] for t in texts]
    return sid, replies


def test_repeats_and_non_answers_do_not_count(client, auth):
    for texts in (["I use a hash map"] * 4, ["I don't know the answer", "idk what that means", "I am not sure at all"]):
        sid, _ = teach(client, auth, texts)
        assert client.post(f"/api/teaching/{sid}/assessment", headers=auth).status_code == 400


def test_mock_teaching_follows_the_answers(client, auth):
    _, replies = teach(client, auth, ["The time complexity is O(n) here", "Space is O(n) for the map"])
    assert "You said" in replies[0] and "complexity, and where" not in replies[0]
    assert "space complexity?" not in replies[1].split("”.")[-1]
    assert replies[0] != replies[1]


def test_mock_assessment_never_claims_mastery(client, auth):
    sid, _ = teach(client, auth, [f"I use a hash map because brute is slow {i}, O(n) time, space, empty" for i in range(6)])
    a = client.post(f"/api/teaching/{sid}/assessment", headers=auth).json()
    assert a["is_mock"] and a["readiness"] == ai.MOCK_READINESS
    assert set(a["scores"].values()) <= {0, 1}
    progress = client.get("/api/progress", headers=auth).json()
    assert progress["good_understanding"] == [] and progress["needs_revision"] == []
    with SessionLocal() as db:  # a row written by the previous version
        db.get(TeachingAssessment, a["id"]).readiness = "Good Understanding"
        db.commit()
    assert client.get(f"/api/teaching/{sid}", headers=auth).json()["assessment"]["readiness"] == ai.MOCK_READINESS


def gemini_scores(score, quotes):
    return json.dumps({"scores": {k: {"score": score, "evidence": quotes.get(k, "")} for k in ai.SCORE_KEYS}})


def test_scores_need_quoted_evidence(client, gemini):
    with SessionLocal() as db:
        problem = db.get(Problem, 1)
    answers = [f"answer number {i} about the hash map" for i in range(5)]
    talk = [{"role": "user", "content": a} for a in answers] + [{"role": "assistant", "content": "the AI said this itself"}]

    def run(quotes):
        gemini(text=gemini_scores(5, quotes))
        data, _ = ai.assess(problem, "balanced", talk)
        return data, ai.readiness(data["scores"], len(answers), data["evidence_messages"])

    data, level = run({k: "invented quotation" for k in ai.SCORE_KEYS})
    assert level == "Needs More Practice" and set(data["scores"].values()) == {1} and data["revision"]
    assert run({k: "the AI said this itself" for k in ai.SCORE_KEYS})[1] == "Needs More Practice"
    assert run({k: answers[0] for k in ai.SCORE_KEYS})[1] == "Developing Understanding"  # one answer is not mastery
    partial = {k: answers[i % 5] for i, k in enumerate(ai.SCORE_KEYS) if k != "space_complexity"}
    assert run(partial)[1] == "Good Understanding"  # an unproven topic blocks the top level
    assert run({k: answers[i % 5] for i, k in enumerate(ai.SCORE_KEYS)})[1] == "Ready to Move Forward"


def test_login_throttle(client, auth):
    body = {"email": "a@example.com", "password": "wrong"}
    codes = [client.post("/api/auth/login", json=body).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]
    register(client, "c@example.com")
    assert client.post("/api/auth/login", json={"email": "c@example.com", "password": "password123"}).status_code == 200
