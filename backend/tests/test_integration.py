"""The full 16-step learner journey through the API (AI mocked)."""
from .conftest import register


def test_full_workflow(client):
    register(client)                                                                  # 1
    token = client.post("/api/auth/login", json={"email": "a@example.com", "password": "password123"}).json()["token"]  # 2
    h = {"Authorization": f"Bearer {token}"}
    two_sum = client.get("/api/problems", headers=h).json()[0]
    pid = two_sum["id"]
    assert client.get(f"/api/problems/{pid}", headers=h).json()["title"] == "Two Sum"  # 3
    assert client.post(f"/api/problems/{pid}/mentor", headers=h, json={"action": "hint"}).status_code == 200  # 4
    client.put(f"/api/problems/{pid}/note", headers=h, json={"content": "v1: hashmap"})  # 5
    book = client.get("/api/notes", headers=h).json()                                  # 6, 7
    assert [n["content"] for n in book] == ["v1: hashmap"]
    client.put(f"/api/problems/{book[0]['problem_id']}/note", headers=h, json={"content": "v2: complement"})  # 8
    assert client.get(f"/api/problems/{pid}/note", headers=h).json()["content"] == "v2: complement"  # 9, 10
    for action in ("summarize", "questions"):                                          # 11, 12
        assert client.post(f"/api/problems/{pid}/revision", headers=h, json={"action": action}).status_code == 200
    sid = client.post("/api/teaching", headers=h, json={"problem_id": pid}).json()["id"]  # 13
    for text in ("I store each number and its index", "Lookup is O(1) average so O(n) overall", "Space is O(n); duplicates work"):
        assert client.post(f"/api/teaching/{sid}/messages", headers=h, json={"content": text}).status_code == 200  # 14
    assert client.post(f"/api/teaching/{sid}/assessment", headers=h).status_code == 201  # 15
    types = [e["type"] for e in client.get("/api/history", headers=h).json()["events"]]  # 16
    assert {"problem_opened", "note_created", "note_edited", "revision_session", "teaching_session", "assessment"} <= set(types)
    other = register(client, "b@example.com")
    assert client.get("/api/notes", headers=other).json() == []
    assert client.get(f"/api/teaching/{sid}", headers=other).status_code == 404
