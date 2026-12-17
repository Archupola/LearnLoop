"""SQLite backup and restore.

  python -m app.backup create
  python -m app.backup list
  python -m app.backup restore <file> [--yes]     (stop LearnLoop first)
"""
import argparse
import sqlite3
import sys
import urllib.request
from contextlib import closing
from datetime import datetime
from pathlib import Path

from .config import BASE, settings

BACKUPS = BASE / "backups"
REQUIRED = {"users", "notes", "problems", "problem_progress", "teaching_sessions"}


class BackupError(Exception):
    pass


def db_path() -> Path:
    if not settings.database_url.startswith("sqlite:///"):
        raise BackupError("Backup/restore works with the SQLite database only. Use your PostgreSQL host's backups.")
    return Path(settings.database_url.removeprefix("sqlite:///"))


def inspect_file(path: Path) -> str | None:
    """Raise unless `path` is a healthy LearnLoop database; return its schema revision."""
    if not path.is_file():
        raise BackupError(f"File not found: {path}")
    try:
        with closing(sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)) as c:
            if c.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise BackupError("That database file is damaged.")
            tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not REQUIRED <= tables:
                raise BackupError("That file is not a LearnLoop database.")
            if "alembic_version" not in tables:
                return None
            row = c.execute("SELECT version_num FROM alembic_version").fetchone()
            return row[0] if row else None
    except sqlite3.DatabaseError:
        raise BackupError("That file is not a readable database.")


def _copy(source: Path, target: Path):
    # SQLite's online backup API: consistent even while the app is writing
    with closing(sqlite3.connect(source)) as src, closing(sqlite3.connect(target)) as dst:
        src.backup(dst)


def create(label: str = "backup") -> Path:
    source = db_path()
    if not source.is_file():
        raise BackupError("There is no database yet, so there is nothing to back up.")
    BACKUPS.mkdir(exist_ok=True)
    target = BACKUPS / f"learnloop-{label}-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
    _copy(source, target)
    inspect_file(target)
    return target


def known_revisions() -> set[str]:
    from alembic.config import Config
    from alembic.script import ScriptDirectory
    config = Config()
    config.set_main_option("script_location", str(BASE / "migrations"))
    return {r.revision for r in ScriptDirectory.from_config(config).walk_revisions()}


def restore(file: Path) -> Path | None:
    """Replace the current database with `file`, keeping a safety copy of the current one."""
    revision = inspect_file(file)
    if revision and revision not in known_revisions():
        raise BackupError("That backup is from a newer LearnLoop version. Update the app first.")
    target = db_path()
    if file.resolve() == target.resolve():
        raise BackupError("Choose a backup file, not the live database.")
    safety = None
    if target.is_file():
        BACKUPS.mkdir(exist_ok=True)
        safety = BACKUPS / f"learnloop-before-restore-{datetime.now():%Y%m%d-%H%M%S-%f}.db"
        _copy(target, safety)
    _copy(file, target)
    from .seed import init_db  # upgrade older backups to the current schema
    init_db()
    return safety


def before_upgrade(head: str):
    """Called at startup: copy an existing database before its schema changes."""
    try:
        path = db_path()
        if path.is_file() and path.stat().st_size and inspect_file(path) != head:
            create("before-upgrade")
    except BackupError:
        pass  # new, empty or non-SQLite database


def running() -> bool:
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        return b"learnloop" in opener.open("http://127.0.0.1:8000/api/health", timeout=1).read()
    except OSError:
        return False


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.backup")
    parser.add_argument("command", choices=["create", "list", "restore"])
    parser.add_argument("file", nargs="?")
    parser.add_argument("--yes", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "create":
            print(f"Backup saved: {create()}")
            return 0
        files = sorted(BACKUPS.glob("*.db"), key=lambda p: p.stat().st_mtime, reverse=True) if BACKUPS.exists() else []
        if args.command == "list":
            print("\n".join(f"{i}. {p.name}" for i, p in enumerate(files, 1)) or "No backups yet.")
            return 0
        choice = (args.file or "").strip().strip('"')
        if not choice:
            print("\n".join(f"{i}. {p.name}" for i, p in enumerate(files, 1)))
            choice = input("Number or file path to restore (Enter to cancel): ").strip().strip('"')
        if not choice:
            print("Cancelled.")
            return 0
        if choice.isdigit() and 1 <= int(choice) <= len(files):
            path = files[int(choice) - 1]
        else:
            path = Path(choice) if Path(choice).is_file() else BACKUPS / choice
        if running():
            raise BackupError("LearnLoop is running. Close it first, then restore.")
        if not args.yes and input(f"Replace current data with {path.name}? Type YES: ") != "YES":
            print("Cancelled.")
            return 0
        safety = restore(path)
        print("Restored." + (f" Your previous data was saved as {safety.name}." if safety else ""))
        return 0
    except BackupError as e:
        print(f"ERROR: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
