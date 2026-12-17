from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from . import backup
from .db import Base, engine
from .models import Problem
from .problems import PROBLEMS


BASELINE = "0001"
BASELINE_TABLES = ("users", "user_settings", "problems", "notes", "problem_progress", "ai_conversations",
                   "ai_messages", "teaching_sessions", "teaching_messages", "teaching_assessments",
                   "learning_activities")


def migrate():
    """Bring the schema up to date without dropping anything."""
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).resolve().parent.parent / "migrations"))
    backup.before_upgrade(ScriptDirectory.from_config(config).get_current_head())
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        tables = set(inspect(connection).get_table_names())
        if "users" in tables and "alembic_version" not in tables:
            # database from before migrations existed: keep its data, add only what is missing
            Base.metadata.create_all(connection, tables=[Base.metadata.tables[t] for t in BASELINE_TABLES])
            command.stamp(config, BASELINE)
        command.upgrade(config, "head")


def init_db():
    """Migrate, then insert/update the problem library. Safe to re-run."""
    migrate()
    with Session(engine) as db:
        for p in PROBLEMS:
            db.merge(Problem(**p))
        db.commit()


if __name__ == "__main__":
    init_db()
    print(f"Database ready with {len(PROBLEMS)} problems.")
