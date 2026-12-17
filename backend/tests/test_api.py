from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError

from app.activity import streaks
from app.db import SessionLocal
from app.models import Note, User

from .conftest import register

EXPECTED = ["Two Sum", "Contains Duplicate", "Valid Anagram", "Group Anagrams", "Top K Frequent Elements",
            "Product of Array Except Self", "Longest Consecutive Sequence", "Best Time to Buy and Sell Stock",
            "Maximum Subarray", "3Sum", "Valid Parentheses", "Binary Search", "Reverse Linked List",
            "Merge Two Sorted Lists", "Maximum Depth of Binary Tree"]


def test_register_login_logout(client):
    h = register(client)
    with SessionLocal() as db:
        assert db.query(User).one().password_hash != "password123"
    ok = client.post("/api/auth/login", json={"email": "A@example.com", "password": "password123"})
    assert ok.status_code == 200
    assert client.post("/api/auth/logout", headers=h).status_code == 204
    assert client.get("/api/profile", headers=h).status_code == 401


def test_invalid_auth(client, auth):
    assert client.post("/api/auth/login", json={"email": "a@example.com", "password": "nope"}).status_code == 401
    assert client.post("/api/auth/register", json={"name": "x", "email": "a@example.com", "password": "password123"}).status_code == 409
    for bad in ({"name": "x", "email": "bad", "password": "password123"},
                {"name": "x", "email": "b@example.com", "password": "short"},
                {"name": "  ", "email": "b@example.com", "password": "password123"},
                {"name": "x", "email": "b@example.com", "password": "p" * 100}):
        assert client.post("/api/auth/register", json=bad).status_code == 422
    assert client.get("/api/profile", headers={"Authorization": "Bearer junk"}).status_code == 401


@pytest.mark.parametrize("path", ["/api/profile", "/api/problems", "/api/problems/1", "/api/notes", "/api/problems/1/note",
                                  "/api/problems/1/mentor", "/api/teaching", "/api/dashboard", "/api/progress", "/api/history"])
def test_protected(client, path):
    assert client.get(path).status_code == 401


def test_all_15_problems_complete(client, auth):
    rows = client.get("/api/problems", headers=auth).json()
    assert [r["title"] for r in rows] == EXPECTED
    for r in rows:
        d = client.get(f"/api/problems/{r['id']}", headers=auth).json()
        assert d["statement"] and d["io"] and d["constraints"] and d["edge_cases"] and d["optimizations"] and d["tags"]
        assert len(d["examples"]) >= 2 and len(d["approaches"]) >= 2
        assert set(d["starter"]) == {"python", "java", "cpp", "javascript"}
        assert all(a["time"].startswith("O(") and a["space"].startswith("O(") for a in d["approaches"])
    assert client.get("/api/problems/99", headers=auth).status_code == 404


def test_code_and_status(client, auth):
    assert client.put("/api/problems/1/code", headers=auth, json={"language": "python", "code": "x=1"}).json()["status"] == "attempted"
    client.put("/api/problems/1/status", headers=auth, json={"status": "solved"})
    d = client.get("/api/problems/1", headers=auth).json()
    assert d["status"] == "solved" and d["code"]["python"] == "x=1"
    assert client.put("/api/problems/1/code", headers=auth, json={"language": "ruby", "code": ""}).status_code == 422


def test_note_crud_uniqueness_search(client, auth):
    assert client.put("/api/problems/1/note", headers=auth, json={"content": "   "}).json() is None
    a = client.put("/api/problems/1/note", headers=auth, json={"content": "use a hashmap"}).json()
    b = client.put("/api/problems/1/note", headers=auth, json={"content": "complement 100% trick"}).json()
    assert a["id"] == b["id"]
    notes = client.get("/api/notes", headers=auth).json()
    assert len(notes) == 1 and notes[0]["content"] == client.get("/api/problems/1/note", headers=auth).json()["content"]
    for q, n in (("two sum", 1), ("COMPLEMENT", 1), ("100%", 1), ("zzz", 0), ("_", 0)):
        assert len(client.get("/api/notes", headers=auth, params={"search": q}).json()) == n, q
    assert client.get("/api/notes", headers=auth, params={"category": "Stack"}).json() == []
    with SessionLocal() as db, pytest.raises(IntegrityError):
        db.add(Note(user_id=1, problem_id=1, content="dup"))
        db.commit()
    assert client.delete("/api/problems/1/note", headers=auth).status_code == 204
    assert client.get("/api/problems/1/note", headers=auth).json() is None
    assert client.delete("/api/problems/1/note", headers=auth).status_code == 404


def test_isolation(client, auth):
    client.put("/api/problems/1/note", headers=auth, json={"content": "secret"})
    client.put("/api/problems/1/code", headers=auth, json={"language": "python", "code": "secret"})
    client.post("/api/problems/1/mentor", headers=auth, json={"action": "chat", "message": "secret"})
    sid = client.post("/api/teaching", headers=auth, json={"problem_id": 1}).json()["id"]
    other = register(client, "b@example.com", "Bob")
    assert client.get("/api/notes", headers=other).json() == []
    assert client.get("/api/problems/1/note", headers=other).json() is None
    assert client.delete("/api/problems/1/note", headers=other).status_code == 404
    assert client.get("/api/problems/1", headers=other).json()["code"] == {}
    assert client.get("/api/problems/1/mentor", headers=other).json()["messages"] == []
    assert client.get("/api/teaching", headers=other).json() == []
    assert client.get(f"/api/teaching/{sid}", headers=other).status_code == 404
    for path, body in (("messages", {"content": "hi"}), ("assessment", None), ("finish", None)):
        assert client.post(f"/api/teaching/{sid}/{path}", headers=other, json=body).status_code == 404
    assert client.get("/api/dashboard", headers=other).json()["notes"] == 0
    assert {e["type"] for e in client.get("/api/history", headers=other).json()["events"]} == {"problem_opened"}  # only his own view
    assert client.get("/api/profile", headers=other).json()["email"] == "b@example.com"


def test_profile(client, auth):
    r = client.patch("/api/profile", headers=auth, json={"name": "New", "language": "cpp", "theme": "light", "ai_style": "concise", "teaching_mode": "interviewer"})
    assert r.json()["language"] == "cpp" and r.json()["name"] == "New"
    assert client.patch("/api/profile", headers=auth, json={"theme": "pink"}).status_code == 422
    register(client, "b@example.com")
    assert client.patch("/api/profile", headers=auth, json={"email": "b@example.com"}).status_code == 409


def test_mentor_and_hints(client, auth):
    levels = [client.post("/api/problems/1/mentor", headers=auth, json={"action": "hint"}).json()["hint_level"] for _ in range(4)]
    assert levels == [1, 2, 3, 3]
    for action in ("explain", "optimize", "alternatives", "dryrun"):
        reply = client.post("/api/problems/12/mentor", headers=auth, json={"action": action}).json()["reply"]
        assert reply["is_mock"] and "MOCK MODE" in reply["content"]
    assert client.post("/api/problems/1/mentor", headers=auth, json={"action": "analyze"}).status_code == 422
    assert len(client.get("/api/problems/1/mentor", headers=auth).json()["messages"]) == 8
    assert client.delete("/api/problems/1/mentor", headers=auth).status_code == 204
    assert client.get("/api/problems/1/mentor", headers=auth).json()["hint_level"] == 0


def test_revision_uses_notes(client, auth):
    assert client.post("/api/problems/1/revision", headers=auth, json={"action": "summarize"}).status_code == 400
    client.put("/api/problems/1/note", headers=auth, json={"content": "UNIQUE-NOTE-TEXT"})
    r = client.post("/api/problems/1/revision", headers=auth, json={"action": "summarize"}).json()
    assert "Summary of your Two Sum notes" in r["reply"]["content"]
    for action in ("explain", "questions", "test"):
        assert client.post("/api/problems/1/revision", headers=auth, json={"action": action}).status_code == 200
    assert client.post("/api/problems/1/revision", headers=auth, json={"action": "answer"}).status_code == 422
    assert client.post("/api/problems/1/revision", headers=auth, json={"action": "answer", "message": "O(n)"}).status_code == 200


def test_teaching_assessment_progress_history(client, auth):
    s = client.post("/api/teaching", headers=auth, json={"problem_id": 1, "mode": "interviewer"}).json()
    url = f"/api/teaching/{s['id']}"
    client.post(url + "/messages", headers=auth, json={"content": "I used a hash map for the complement lookup"})
    assert client.post(url + "/assessment", headers=auth).status_code == 400
    for text in ("Nested loops are O(n^2) but lookup is O(1) average", "Space is O(n) and duplicates are checked before insert"):
        client.post(url + "/messages", headers=auth, json={"content": text})
    a = client.post(url + "/assessment", headers=auth)
    assert a.status_code == 201 and a.json()["is_mock"] and a.json()["readiness"] == "Not evaluated (mock demo)"
    assert client.get(url, headers=auth).json()["assessment"]["id"] == a.json()["id"]
    assert client.post(url + "/messages", headers=auth, json={"content": "more please"}).status_code == 200
    assert client.post(url + "/finish", headers=auth).json()["status"] == "finished"
    assert client.post(url + "/messages", headers=auth, json={"content": "x"}).status_code == 409
    p = client.get("/api/progress", headers=auth).json()
    assert p["teaching_completed"] == 1 and p["needs_revision"] == [] == p["good_understanding"]  # mock results are not counted
    assert p["current_streak"] == 1 == p["longest_streak"]
    types = {e["type"] for e in client.get("/api/history", headers=auth).json()["events"]}
    assert {"teaching_session", "assessment"} <= types


def test_dashboard_empty(client, auth):
    d = client.get("/api/dashboard", headers=auth).json()
    assert d["total_problems"] == 15
    assert d["attempted"] == d["solved"] == d["notes"] == d["current_streak"] == 0


def test_streak_math():
    days = {date(2026, 1, d) for d in (1, 2, 3, 10, 11)}
    assert streaks(days, date(2026, 1, 12)) == (2, 3)
    assert streaks(days, date(2026, 1, 13)) == (0, 3)
    assert streaks(set(), date(2026, 1, 1)) == (0, 0)


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok", "app": "learnloop", "database": "ok", "ai_mode": "mock",
                                               "demo_mode": True, "code_execution": False}
