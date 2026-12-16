import flet as ft


class AccountsView:
    """Displays account information securely."""

    def __init__(self, on_view_contact):
        self.on_view_contact = on_view_contact

        self.target_user_id = ft.TextField(
            label="User ID",
            width=300,
        )

        self.contact_info = ft.Text(
            "Contact information will appear here."
        )

        self.message = ft.Text()

    def view_contact_clicked(self, e):
        user_id = self.target_user_id.value

        if not user_id:
            self.contact_info.value = "Contact information is hidden."
            self.message.value = "Please enter a User ID."
            self.message.color = ft.Colors.RED
            return

        self.on_view_contact(user_id)

    def build(self):
        return ft.Column(
            [
                ft.Text(
                    "Accounts Management",
                    size=24,
                    weight=ft.FontWeight.BOLD,
                ),
                self.target_user_id,
                ft.Button(
                    content="View Contact",
                    on_click=self.view_contact_clicked,
                ),
                self.contact_info,
                self.message,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=15,
        )
