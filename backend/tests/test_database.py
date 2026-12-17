from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError
import pytest

from app.config import BASE
from app.db import Base, SessionLocal, engine
from app.models import LearningActivity, Note, Problem, TeachingMessage, TeachingSession, User
from app.problems import PROBLEMS
from app.seed import BASELINE_TABLES, init_db

from .conftest import register


def wipe():
    Base.metadata.drop_all(engine)
    with engine.begin() as c:
        c.execute(text("DROP TABLE IF EXISTS alembic_version"))


def version():
    with engine.connect() as c:
        return c.execute(text("select version_num from alembic_version")).scalar()


def test_migrations_match_models():
    wipe()
    init_db()
    with engine.connect() as c:
        assert compare_metadata(MigrationContext.configure(c), Base.metadata) == []
    assert version() == "0002"


def test_upgrading_an_old_database_keeps_user_data():
    wipe()
    config = Config()
    config.set_main_option("script_location", str(BASE / "migrations"))
    with engine.begin() as c:  # the schema exactly as the first release had it, without version tracking
        config.attributes["connection"] = c
        command.upgrade(config, "0001")
        c.execute(text("drop table alembic_version"))
        c.execute(text("insert into users (id, name, email, password_hash, token_version, created_at) "
                       "values (1, 'Old', 'old@example.com', 'h', 0, '2026-01-01 00:00:00')"))
    with SessionLocal() as db:
        db.add(Problem(**PROBLEMS[0]))
        db.flush()
        db.add(Note(user_id=1, problem_id=1, content="keep me"))
        db.commit()
    init_db()
    init_db()  # re-running is harmless
    with SessionLocal() as db:
        assert db.query(Note).one().content == "keep me"
        assert db.query(User).one().name == "Old" and db.query(User).one().is_demo is False
    assert version() == "0002" and set(BASELINE_TABLES) <= set(inspect(engine).get_table_names())


def test_constraints_and_cascades(client, auth):
    client.put("/api/problems/1/note", headers=auth, json={"content": "n"})
    sid = client.post("/api/teaching", headers=auth, json={"problem_id": 1}).json()["id"]
    with SessionLocal() as db, pytest.raises(IntegrityError):
        db.add(Note(user_id=1, problem_id=1, content="second"))
        db.commit()
    with SessionLocal() as db, pytest.raises(IntegrityError):
        db.add(TeachingMessage(session_id=9999, role="user", content="orphan"))
        db.commit()
    with SessionLocal() as db, pytest.raises(IntegrityError):
        db.add(LearningActivity(user_id=9999, type="x"))
        db.commit()
    with SessionLocal() as db:
        db.delete(db.get(TeachingSession, sid))
        db.commit()
        assert db.query(TeachingMessage).count() == 0
        db.delete(db.get(User, 1))
        db.commit()
        assert db.query(Note).count() == 0 and db.query(LearningActivity).count() == 0


def test_dashboard_counts_only_own_rows(client, auth):
    client.put("/api/problems/1/status", headers=auth, json={"status": "solved"})
    client.put("/api/problems/2/status", headers=auth, json={"status": "attempted"})
    client.put("/api/problems/1/note", headers=auth, json={"content": "n"})
    d = client.get("/api/dashboard", headers=auth).json()
    assert (d["attempted"], d["solved"], d["notes"]) == (2, 1, 1)
    other = client.get("/api/dashboard", headers=register(client, "b@example.com")).json()
    assert (other["attempted"], other["solved"], other["notes"], other["recent"]) == (0, 0, 0, [])
