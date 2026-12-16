
from src.data.database import get_database_connection
from src.services.auth import (
    authenticate_user,
    issue_token,
    user_from_token,
)
from src.services.rbac import record_audit_log


class LoginViewModel:
    """Handles login authentication and session validation."""

    def login(self, username: str, password: str):
        db = get_database_connection()

        try:
            success, user, result_message = authenticate_user(
                db,
                username,
                password,
            )

            if not success:
                record_audit_log(
                    db,
                    None,
                    "LOGIN_FAILED",
                    "authentication",
                    None,
                    "Login attempt rejected.",
                )

                db.commit()

                return False, None, None, result_message

            token = issue_token(user["id"])

            verified_user_id = user_from_token(db, token)

            if verified_user_id != user["id"]:
                db.rollback()

                return (
                    False,
                    None,
                    None,
                    "Session validation failed.",
                )

            record_audit_log(
                db,
                user["id"],
                "LOGIN_SUCCESS",
                "user",
                user["id"],
                "User logged in successfully.",
            )

            db.commit()

            return (
                True,
                user,
                token,
                f"Welcome, {user['full_name']}!",
            )

        finally:
            db.close()

    def validate_session(self, token: str):
        """Validate an existing JWT session."""

        if not token:
            return None

        db = get_database_connection()

        try:
            return user_from_token(db, token)
        finally:
            db.close()
