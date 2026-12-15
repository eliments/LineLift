
import asyncio
import logging
import flet as ft

from src.data.database import get_database_connection

from src.viewmodels.login_viewmodel import LoginViewModel
from src.viewmodels.admin_viewmodel import AdminViewModel
from src.viewmodels.accounts_viewmodel import AccountsViewModel

from src.views.accounts_view import AccountsView
from src.views.login_view import LoginView
from src.views.admin_view import AdminView

from src.services.auth import (
    user_from_token,
    logout,
    require_jwt_secret,
)

from src.services.rbac import (
    get_user_roles,
    get_user_permissions,
    get_audit_logs,
    record_audit_log,
)

logger = logging.getLogger(__name__)

SESSION_CHECK_INTERVAL = 30


def main(page: ft.Page):
    require_jwt_secret()

    login_viewmodel = LoginViewModel()
    admin_viewmodel = AdminViewModel()
    accounts_viewmodel = AccountsViewModel()

    page.title = "LineLift"
    page.window.width = 500
    page.window.height = 750

    message = ft.Text()
    access_info = ft.Text()

    audit_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("ID")),
            ft.DataColumn(ft.Text("Actor")),
            ft.DataColumn(ft.Text("Action")),
            ft.DataColumn(ft.Text("Target")),
            ft.DataColumn(ft.Text("Details")),
            ft.DataColumn(ft.Text("Date")),
        ],
        rows=[],
    )

    def validate_session():
        token = page.session.store.get("auth_token")

        if not token:
            return None

        db = get_database_connection()

        try:
            return user_from_token(db, token)
        finally:
            db.close()

    def update_auth_buttons(is_logged_in):
        dashboard_button.disabled = not is_logged_in
        logout_button.disabled = not is_logged_in
        audit_logs_button.disabled = not is_logged_in
        admin_button.disabled = not is_logged_in
        accounts_button.disabled = not is_logged_in
        page.update()

    def handle_expired_session():
        if page.session.store.contains_key("auth_token"):
            page.session.store.remove("auth_token")

        if page.session.store.contains_key("user_id"):
            page.session.store.remove("user_id")

        dashboard_button.disabled = True
        logout_button.disabled = True
        audit_logs_button.disabled = True
        admin_button.disabled = True
        accounts_button.disabled = True

        admin_panel.visible = False
        accounts_panel.visible = False

        access_info.value = ""

        login_view.password_field.value = ""
        admin_view.password.value = ""

        accounts_view.contact_info.value = (
            "Contact information is hidden."
        )
        accounts_view.message.value = ""
        admin_view.message.value = ""

        audit_table.rows = []

        message.value = "Session expired. Please log in again."
        message.color = ft.Colors.RED

        page.update()

    async def check_session_periodically():
        while True:
            await asyncio.sleep(SESSION_CHECK_INTERVAL)

            token = page.session.store.get("auth_token")

            if not token:
                continue

            try:
                user_id = validate_session()

            except Exception:
                logger.exception(
                    "Automatic session validation failed."
                )
                continue

            if user_id is None:
                handle_expired_session()

                # Keep monitoring so a new login is also checked.
                continue

    def handle_login(username, password):
        success, user, token, result_message = login_viewmodel.login(
            username,
            password,
        )

        login_view.message.value = result_message

        if success:
            login_view.message.color = ft.Colors.GREEN

            page.session.store.set("auth_token", token)
            page.session.store.set("user_id", user["id"])

            update_auth_buttons(True)

        else:
            login_view.message.color = ft.Colors.RED

        login_view.password_field.value = ""
        page.update()

    login_view = LoginView(
        on_login=handle_login,
    )

    def get_current_user_access():
        user_id = validate_session()

        if user_id is None:
            return None

        db = get_database_connection()

        try:
            roles = get_user_roles(db, user_id)
            permissions = get_user_permissions(db, user_id)

            return {
                "user_id": user_id,
                "roles": roles,
                "permissions": permissions,
            }

        finally:
            db.close()

    def handle_view_contact(target_user_id):
        actor_id = validate_session()

        if actor_id is None:
            handle_expired_session()
            return

        try:
            target_user_id = int(target_user_id)

        except (ValueError, TypeError):
            accounts_view.contact_info.value = (
                "Contact information is hidden."
            )
            accounts_view.message.value = (
                "Please enter a valid User ID."
            )
            accounts_view.message.color = ft.Colors.RED
            page.update()
            return

        try:
            contact = accounts_viewmodel.get_contact(
                target_user_id,
                actor_id,
            )

            if contact is None:
                accounts_view.contact_info.value = (
                    "No contact information found."
                )
                accounts_view.message.value = ""
            else:
                accounts_view.contact_info.value = (
                    f"Contact: {contact}"
                )
                accounts_view.message.value = (
                    "Contact information retrieved."
                )

            accounts_view.message.color = ft.Colors.GREEN

        except PermissionError:
            accounts_view.contact_info.value = (
                "Contact information is hidden."
            )
            accounts_view.message.value = (
                "Access denied. You do not have permission."
            )
            accounts_view.message.color = ft.Colors.RED

        except Exception:
            logger.exception(
                "Contact information retrieval failed."
            )
            accounts_view.contact_info.value = (
                "Contact information is hidden."
            )
            accounts_view.message.value = (
                "An unexpected error occurred. Please try again."
            )
            accounts_view.message.color = ft.Colors.RED

        page.update()

    def open_audit_logs(e):
        user_id = validate_session()

        if user_id is None:
            handle_expired_session()
            return

        db = get_database_connection()

        try:
            logs = get_audit_logs(db, user_id, limit=100)

        except PermissionError:
            message.value = (
                "Access denied. You cannot view audit logs."
            )
            message.color = ft.Colors.RED
            page.update()
            return

        finally:
            db.close()

        audit_table.rows = []

        for log in logs:
            audit_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(log["id"]))),
                        ft.DataCell(ft.Text(str(log["actor_id"]))),
                        ft.DataCell(ft.Text(log["action"])),
                        ft.DataCell(ft.Text(str(log["target_type"]))),
                        ft.DataCell(ft.Text(str(log["details"]))),
                        ft.DataCell(ft.Text(str(log["created_at"]))),
                    ]
                )
            )

        message.value = f"Loaded {len(logs)} audit log records."
        message.color = ft.Colors.GREEN

        page.update()

    def open_dashboard(e):
        access = get_current_user_access()

        if access is None:
            handle_expired_session()
            return

        roles_text = (
            ", ".join(sorted(access["roles"]))
            or "No roles assigned"
        )

        permissions_text = (
            ", ".join(sorted(access["permissions"]))
            or "No permissions assigned"
        )

        access_info.value = (
            f"User ID: {access['user_id']}\n"
            f"Roles: {roles_text}\n"
            f"Permissions: {permissions_text}"
        )

        message.value = "Protected access granted."
        message.color = ft.Colors.GREEN

        page.update()

    def open_admin_management(e):
        access = get_current_user_access()

        if access is None:
            handle_expired_session()
            return

        if "Administrator" not in access["roles"]:
            message.value = (
                "Access denied. Administrator role required."
            )
            message.color = ft.Colors.RED
            page.update()
            return

        admin_panel.visible = True
        admin_view.message.value = "Administrator access granted."
        admin_view.message.color = ft.Colors.GREEN

        page.update()

    def perform_admin_action(
        action,
        target_user_id,
        role_name,
        password,
    ):
        actor_id = validate_session()

        if actor_id is None:
            handle_expired_session()
            return

        try:
            target_user_id = int(target_user_id)

        except (ValueError, TypeError):
            admin_view.message.value = (
                "Please enter a valid Target User ID."
            )
            admin_view.message.color = ft.Colors.RED
            page.update()
            return

        try:
            if action == "assign":
                success, result = admin_viewmodel.assign_user_role(
                    actor_id,
                    target_user_id,
                    role_name,
                    password,
                )

            elif action == "remove":
                success, result = admin_viewmodel.remove_user_role(
                    actor_id,
                    target_user_id,
                    role_name,
                    password,
                )

            elif action == "deactivate":
                success, result = admin_viewmodel.deactivate_account(
                    actor_id,
                    target_user_id,
                    password,
                )

            else:
                success = False
                result = "Unknown administrative action."

        except Exception:
            logger.exception("Administrative action failed.")
            admin_view.message.value = (
                "An unexpected error occurred. Please try again."
            )
            admin_view.message.color = ft.Colors.RED
            page.update()
            return

        admin_view.message.value = result
        admin_view.message.color = (
            ft.Colors.GREEN if success else ft.Colors.RED
        )

        page.update()

    def handle_assign_role(target_user_id, role_name, password):
        perform_admin_action(
            "assign",
            target_user_id,
            role_name,
            password,
        )

    def handle_remove_role(target_user_id, role_name, password):
        perform_admin_action(
            "remove",
            target_user_id,
            role_name,
            password,
        )

    def handle_deactivate_user(target_user_id, password):
        perform_admin_action(
            "deactivate",
            target_user_id,
            None,
            password,
        )

    admin_view = AdminView(
        on_assign_role=handle_assign_role,
        on_remove_role=handle_remove_role,
        on_deactivate_user=handle_deactivate_user,
    )

    accounts_view = AccountsView(
        on_view_contact=handle_view_contact,
    )

    accounts_panel = accounts_view.build()
    accounts_panel.visible = False

    admin_panel = admin_view.build()
    admin_panel.visible = False

    def logout_user(e):
        token = page.session.store.get("auth_token")
        user_id = page.session.store.get("user_id")

        logout_success = False

        if token:
            db = None

            try:
                db = get_database_connection()
                logout_success = logout(db, token)

                if logout_success:
                    record_audit_log(
                        db,
                        user_id,
                        "LOGOUT",
                        "user",
                        user_id,
                        "User logged out successfully.",
                    )
                    db.commit()

            except Exception:
                logger.exception("Logout processing failed.")

            finally:
                if db is not None:
                    db.close()

        if page.session.store.contains_key("auth_token"):
            page.session.store.remove("auth_token")

        if page.session.store.contains_key("user_id"):
            page.session.store.remove("user_id")

        dashboard_button.disabled = True
        logout_button.disabled = True
        audit_logs_button.disabled = True
        admin_button.disabled = True
        accounts_button.disabled = True

        admin_panel.visible = False
        accounts_panel.visible = False

        if logout_success:
            message.value = "You have been logged out."
            message.color = ft.Colors.GREEN
        else:
            message.value = (
                "Local session ended. Token revocation could not be confirmed."
            )
            message.color = ft.Colors.RED

        login_view.password_field.value = ""
        admin_view.password.value = ""
        access_info.value = ""

        accounts_view.contact_info.value = (
            "Contact information is hidden."
        )
        accounts_view.message.value = ""
        admin_view.message.value = ""

        audit_table.rows = []

        page.update()

    logout_button = ft.Button(
        content="Logout",
        width=300,
        on_click=logout_user,
        disabled=True,
    )

    dashboard_button = ft.Button(
        content="Open Dashboard",
        width=300,
        on_click=open_dashboard,
        disabled=True,
    )

    audit_logs_button = ft.Button(
        content="Open Audit Logs",
        width=300,
        on_click=open_audit_logs,
        disabled=True,
    )

    admin_button = ft.Button(
        content="Open Admin Management",
        width=300,
        on_click=open_admin_management,
        disabled=True,
    )

    def open_accounts_management(e):
        access = get_current_user_access()

        if access is None:
            handle_expired_session()
            return

        if "user:contact:view" not in access["permissions"]:
            accounts_panel.visible = False
            accounts_view.contact_info.value = (
                "Contact information is hidden."
            )
            accounts_view.message.value = (
                "Access denied. You do not have permission "
                "to access Accounts Management."
            )
            accounts_view.message.color = ft.Colors.RED

            message.value = (
                "Access denied. Accounts Management permission required."
            )
            message.color = ft.Colors.RED

            page.update()
            return

        accounts_panel.visible = True
        accounts_view.message.value = (
            "Accounts Management opened."
        )
        accounts_view.message.color = ft.Colors.GREEN

        page.update()

    accounts_button = ft.Button(
        content="Open Accounts Management",
        width=300,
        on_click=open_accounts_management,
        disabled=True,
    )

    page.add(
        ft.ListView(
            controls=[
                login_view.build(),
                logout_button,
                dashboard_button,
                audit_logs_button,
                admin_button,
                accounts_button,
                admin_panel,
                accounts_panel,
                message,
                access_info,
                audit_table,
            ],
            expand=True,
            spacing=15,
            padding=20,
            auto_scroll=False,
        )
    )

    page.run_task(check_session_periodically)


if __name__ == "__main__":
    ft.run(main)
