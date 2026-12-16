
import flet as ft


class AdminView:
    """Displays administrative user management controls."""

    def __init__(
        self,
        on_assign_role,
        on_remove_role,
        on_deactivate_user,
    ):
        self.on_assign_role = on_assign_role
        self.on_remove_role = on_remove_role
        self.on_deactivate_user = on_deactivate_user

        self.target_user_id = ft.TextField(
            label="Target User ID",
            width=300,
        )

        self.role_name = ft.TextField(
            label="Role Name",
            width=300,
        )

        self.password = ft.TextField(
            label="Confirm Your Password",
            password=True,
            can_reveal_password=True,
            width=300,
        )

        self.message = ft.Text()

    def assign_role_clicked(self, e):
        password = self.password.value
        self.password.value = ""

        self.on_assign_role(
            self.target_user_id.value,
            self.role_name.value,
            password,
        )

    def remove_role_clicked(self, e):
        password = self.password.value
        self.password.value = ""

        self.on_remove_role(
            self.target_user_id.value,
            self.role_name.value,
            password,
    )

    def deactivate_user_clicked(self, e):
        password = self.password.value
        self.password.value = ""

        self.on_deactivate_user(
            self.target_user_id.value,
            password,
        )


    def build(self):
        return ft.Column(
            [
                ft.Text(
                    "Admin Management",
                    size=24,
                    weight=ft.FontWeight.BOLD,
                ),
                self.target_user_id,
                self.role_name,
                self.password,
                ft.Button(
                    content="Assign Role",
                    on_click=self.assign_role_clicked,
                ),
                ft.Button(
                    content="Remove Role",
                    on_click=self.remove_role_clicked,
                ),
                ft.Button(
                    content="Deactivate User",
                    on_click=self.deactivate_user_clicked,
                ),
                self.message,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=15,
        )
