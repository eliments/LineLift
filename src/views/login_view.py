import flet as ft


class LoginView:
    """Displays the LineLift login screen."""

    def __init__(self, on_login):
        self.on_login = on_login

        self.username_field = ft.TextField(
            label="Username",
            width=300,
        )

        self.password_field = ft.TextField(
            label="Password",
            password=True,
            can_reveal_password=True,
            width=300,
        )

        self.message = ft.Text()

        self.login_button = ft.Button(
            content="Login",
            width=300,
            on_click=self.handle_login,
        )

    def handle_login(self, e):
        self.on_login(
            self.username_field.value or "",
            self.password_field.value or "",
        )

    def build(self):
        return ft.Column(
            [
                ft.Text(
                    "LineLift",
                    size=30,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Text("Campus Queue Management System"),
                self.username_field,
                self.password_field,
                self.login_button,
                self.message,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=15,
        )