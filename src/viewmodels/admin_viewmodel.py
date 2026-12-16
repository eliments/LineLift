from src.data.database import get_database_connection
from src.services.auth import verify_user_password
from src.services.rbac import (
    assign_role,
    deactivate_user,
    get_user_permissions,
    get_user_roles,
    remove_role,
)


class AdminViewModel:
    """Handles administrative user and role management."""

    def get_user_access(self, user_id):
        db = get_database_connection()

        try:
            return {
                "roles": get_user_roles(db, user_id),
                "permissions": get_user_permissions(db, user_id),
            }
        finally:
            db.close()

    def verify_admin_password(self, actor_id, password):
        db = get_database_connection()

        try:
            return verify_user_password(
                db,
                actor_id,
                password,
            )
        finally:
            db.close()

    def assign_user_role(
        self,
        actor_id,
        target_user_id,
        role_name,
        password,
    ):
        db = get_database_connection()

        try:
            if not verify_user_password(db, actor_id, password):
                return False, "Password confirmation failed."

            assign_role(
                db,
                actor_id,
                target_user_id,
                role_name,
            )

            db.commit()
            return True, "Role assigned successfully."

        except (PermissionError, ValueError) as error:
            db.rollback()
            return False, str(error)

        finally:
            db.close()

    def remove_user_role(
        self,
        actor_id,
        target_user_id,
        role_name,
        password,
    ):
        db = get_database_connection()

        try:
            if not verify_user_password(db, actor_id, password):
                return False, "Password confirmation failed."

            remove_role(
                db,
                actor_id,
                target_user_id,
                role_name,
            )

            db.commit()
            return True, "Role removed successfully."

        except (PermissionError, ValueError) as error:
            db.rollback()
            return False, str(error)

        finally:
            db.close()

    def deactivate_account(
        self,
        actor_id,
        target_user_id,
        password,
    ):
        db = get_database_connection()

        try:
            if not verify_user_password(db, actor_id, password):
                return False, "Password confirmation failed."

            deactivate_user(
                db,
                actor_id,
                target_user_id,
            )

            db.commit()
            return True, "Account deactivated successfully."

        except (PermissionError, ValueError) as error:
            db.rollback()
            return False, str(error)

        finally:
            db.close()