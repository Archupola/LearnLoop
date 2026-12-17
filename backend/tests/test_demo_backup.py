import pytest

from app import backup
from app.config import settings
from app.db import SessionLocal, engine
from app.models import Note, User

from .conftest import register


def token_header(r):
    return {"Authorization": f"Bearer {r.json()['token']}"}


def test_demo_is_separate_labelled_and_removed_on_logout(client, auth):
    client.put("/api/problems/1/note", headers=auth, json={"content": "my real note"})
    r = client.post("/api/auth/demo")
    assert r.status_code == 201 and r.json()["user"]["is_demo"] is True
    demo = token_header(r)
    notes = client.get("/api/notes", headers=demo).json()
    assert len(notes) == 2 and all(n["content"].startswith("SAMPLE NOTE") for n in notes)
    assert [n["content"] for n in client.get("/api/notes", headers=auth).json()] == ["my real note"]
    assert client.get("/api/profile", headers=auth).json()["is_demo"] is False
    assert client.patch("/api/profile", headers=demo, json={"email": "x@example.com"}).status_code == 400
    assert client.get("/api/progress", headers=demo).json()["good_understanding"] == []
    assert client.post("/api/auth/logout", headers=demo).status_code == 204
    with SessionLocal() as db:
        assert db.query(User).count() == 1 and db.query(Note).one().content == "my real note"


def test_demo_can_be_turned_off(client, monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", False)
    assert client.post("/api/auth/demo").status_code == 404


sqlite_only = pytest.mark.skipif(engine.dialect.name != "sqlite", reason="SQLite backup")


@sqlite_only
def test_backup_and_restore(client, auth, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(backup, "BACKUPS", tmp_path)
    client.put("/api/problems/1/note", headers=auth, json={"content": "before"})
    saved = backup.create()
    client.put("/api/problems/1/note", headers=auth, json={"content": "after"})
    safety = backup.restore(saved)
    assert client.get("/api/problems/1/note", headers=auth).json()["content"] == "before"
    backup.restore(safety)  # the safety copy brings the newer data back
    assert client.get("/api/problems/1/note", headers=auth).json()["content"] == "after"
    assert backup.main(["list"]) == 0 and saved.name in capsys.readouterr().out
    monkeypatch.setattr(backup, "running", lambda: True)
    assert backup.main(["restore", str(saved), "--yes"]) == 1


@sqlite_only
def test_restore_rejects_bad_files_and_keeps_data(client, auth, tmp_path, monkeypatch):
    monkeypatch.setattr(backup, "BACKUPS", tmp_path)
    client.put("/api/problems/1/note", headers=auth, json={"content": "safe"})
    junk = tmp_path / "junk.db"
    junk.write_bytes(b"not a database" * 100)
    newer = backup.create()
    import sqlite3
    with sqlite3.connect(newer) as c:
        c.execute("update alembic_version set version_num='9999'")
    c.close()
    for bad in (junk, newer, tmp_path / "missing.db"):
        with pytest.raises(backup.BackupError):
            backup.restore(bad)
    assert client.get("/api/problems/1/note", headers=auth).json()["content"] == "safe"


def test_security_headers(client):
    h = client.get("/api/health").headers
    assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY" and h["cache-control"] == "no-store"
    register(client)
