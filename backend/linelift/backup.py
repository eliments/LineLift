
"""SQLite database backup and restore utilities for LineLift."""

import sqlite3
from contextlib import closing
from pathlib import Path


def verify_database(database_path):
    """Check whether a SQLite database passes its integrity check."""
    path = Path(database_path)

    if not path.is_file():
        raise FileNotFoundError(f"Database not found: {path}")

    with closing(sqlite3.connect(path)) as connection:
        result = connection.execute("PRAGMA integrity_check").fetchone()[0]

    if result != "ok":
        raise sqlite3.DatabaseError(
            f"Database integrity check failed: {result}"
        )

    return True


def create_backup(source_path, backup_path):
    """Create a consistent SQLite backup without copying database files directly."""
    source = Path(source_path)
    destination = Path(backup_path)

    if not source.is_file():
        raise FileNotFoundError(f"Source database not found: {source}")

    if source.resolve() == destination.resolve():
        raise ValueError("Backup destination must differ from the source.")

    if destination.exists():
        raise FileExistsError(f"Backup already exists: {destination}")

    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        with closing(sqlite3.connect(source)) as original:
            with closing(sqlite3.connect(destination)) as backup:
                original.backup(backup)

        verify_database(destination)

    except Exception:
        if destination.exists():
            destination.unlink()
        raise

    return destination


def restore_backup(backup_path, destination_path):
    """Restore a backup into a new database file without overwriting existing data."""
    backup = Path(backup_path)
    destination = Path(destination_path)

    if not backup.is_file():
        raise FileNotFoundError(f"Backup not found: {backup}")

    if backup.resolve() == destination.resolve():
        raise ValueError("Restore destination must differ from the backup.")

    verify_database(backup)

    if destination.exists():
        raise FileExistsError(
            f"Restore destination already exists: {destination}"
        )

    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        with closing(sqlite3.connect(backup)) as original:
            with closing(sqlite3.connect(destination)) as restored:
                original.backup(restored)

        verify_database(destination)

    except Exception:
        if destination.exists():
            destination.unlink()
        raise

    return destination
