
import sqlite3
from pathlib import Path

from src.data.seed_demo import DATABASE_PATH


def test_live_audit_log_protection():
    db = sqlite3.connect(DATABASE_PATH)

    try:
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("BEGIN")

        # Insert a temporary audit record.
        db.execute("""
            INSERT INTO audit_logs (actor_id, action)
            VALUES (NULL, 'TEST_AUDIT_PROTECTION')
        """)

        audit_id = db.execute(
            "SELECT last_insert_rowid()"
        ).fetchone()[0]

        # Updating should be blocked.
        try:
            db.execute(
                "UPDATE audit_logs SET action = ? WHERE id = ?",
                ("MODIFIED", audit_id),
            )
            assert False, "Audit log update was not blocked."
        except sqlite3.IntegrityError:
            pass

        # Deleting should be blocked.
        try:
            db.execute(
                "DELETE FROM audit_logs WHERE id = ?",
                (audit_id,),
            )
            assert False, "Audit log deletion was not blocked."
        except sqlite3.IntegrityError:
            pass

    finally:
        db.rollback()
        db.close()
