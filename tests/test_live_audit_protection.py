
import sqlite3

from src.data.seed_demo import SCHEMA_PATH


def test_live_audit_log_protection(tmp_path):
    database_path = tmp_path / "test_audit.db"
    db = sqlite3.connect(database_path)

    try:
        db.execute("PRAGMA foreign_keys = ON")

        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        db.executescript(schema)

        db.execute("BEGIN")

        db.execute("""
            INSERT INTO audit_logs (actor_id, action)
            VALUES (NULL, 'TEST_AUDIT_PROTECTION')
        """)

        audit_id = db.execute(
            "SELECT last_insert_rowid()"
        ).fetchone()[0]

        try:
            db.execute(
                "UPDATE audit_logs SET action = ? WHERE id = ?",
                ("MODIFIED", audit_id),
            )
            assert False, "Audit log update was not blocked."
        except sqlite3.IntegrityError:
            pass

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
