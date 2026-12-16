"""Admin view (page 3): capacity, today's report, closures, accounts, permission matrix."""
import flet as ft

from .. import theme as T
from ..api import ApiError
from ..widgets import CalendarPanel, ClosedBanner, Live, back_button, mounted


def office_settings(app, o, issued):
    number = ft.KeyboardType.NUMBER
    cap = T.field(value=str(o["capacity"]), keyboard_type=number)
    avg = T.field(value=str(o["avg_minutes"]), keyboard_type=number)
    slot = T.field(value=str(o.get("slot_capacity", 5)), keyboard_type=number)

    def save(e):
        try:
            app.api.set_office(o["id"], int(cap.value), int(avg.value), int(slot.value))
            app.toast(f"{o['name']} will accept {cap.value} students today.")
            app.refresh_now()
        except ValueError:
            app.toast("Type whole numbers only.", True)
        except ApiError as err:
            app.toast(err.message, True)
    return T.outlined(ft.Column(spacing=8, controls=[
        T.h3(o["name"]), T.muted(f"{issued} {'number' if issued == 1 else 'numbers'} issued so far today", 15),
        T.labeled("Students to accommodate per day", cap, note="How many numbers this office gives out each day."),
        T.labeled("Minutes per student", avg, note="Used to estimate each student's waiting time."),
        T.labeled("Appointments per time slot", slot, note="How many students may book the same appointment time."),
        ft.Row([T.primary("Save changes", save)])],
        horizontal_alignment=T.STRETCH))



class ReportPanel(Live):
    def fetch(self):
        return self.app.api.report()

    def build(self, rep):
        def stat(label, value):
            return ft.Container(
                expand=1,
                padding=ft.Padding.symmetric(horizontal=10, vertical=6),
                border_radius=8,
                bgcolor=T.a(T.WHITE, 0.08),
                content=ft.Column(
                    spacing=0,
                    tight=True,
                    controls=[
                        T.muted(label, 12),
                        T.text(
                            "—" if value is None else str(value),
                            16,
                            T.W.W_700
                        )
                    ]
                )
            )

        cards = []

        for r in rep["offices"]:
            avg = lambda v: None if v is None else f"{v} min"

            cards.append(
                T.outlined(
                    ft.Column(
                        spacing=8,
                        controls=[
                            T.h3(r["name"]),
                            *self.stat_rows([
                                stat("Issued", r["issued"]),
                                stat("Served", r["served"]),
                                stat("No-shows", r["no_shows"]),
                                stat("Cancelled", r["cancelled"]),
                                stat("Avg wait", avg(r["avg_wait_minutes"])),
                                stat("Avg service", avg(r["avg_service_minutes"])),
                                stat("Peak hour", r["peak_hour"])
                            ])
                        ],
                        horizontal_alignment=T.STRETCH
                    )
                )
            )

        # Compare the performance of all offices.
        table = ft.DataTable(
            columns=[
                ft.DataColumn(label=ft.Text("Office")),
                ft.DataColumn(label=ft.Text("Issued"), numeric=True),
                ft.DataColumn(label=ft.Text("Served"), numeric=True),
                ft.DataColumn(label=ft.Text("No-shows"), numeric=True),
                ft.DataColumn(label=ft.Text("Cancelled"), numeric=True),
                ft.DataColumn(label=ft.Text("Avg wait"), numeric=True),
                ft.DataColumn(label=ft.Text("Avg service"), numeric=True)
            ],
            rows=[
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(str(r["name"]))),
                        ft.DataCell(ft.Text(str(r["issued"]))),
                        ft.DataCell(ft.Text(str(r["served"]))),
                        ft.DataCell(ft.Text(str(r["no_shows"]))),
                        ft.DataCell(ft.Text(str(r["cancelled"]))),
                        ft.DataCell(ft.Text(avg(r["avg_wait_minutes"]) or "—")),
                        ft.DataCell(ft.Text(avg(r["avg_service_minutes"]) or "—"))
                    ]
                )
                for r in rep["offices"]
            ],
            column_spacing=16,
            data_row_min_height=45,
            heading_row_height=45
        )

        return ft.Column(
            controls=[
                *cards,
                T.h3("Office Performance Comparison"),
                ft.Row(
                    controls=[table],
                    scroll=ft.ScrollMode.AUTO
                )
            ],
            spacing=12
        )

    def stat_rows(self, stats):
        per = 2 if self.app.mobile else 4
        return [
            ft.Row(
                stats[i:i + per] +
                [ft.Container(expand=1)] * (per - len(stats[i:i + per])),
                spacing=8
            )
            for i in range(0, len(stats), per)
        ]


class AccountsPanel:
    def __init__(self, app, offices):
        self.app, self.offices = app, offices
        self.root = ft.Column(spacing=12)
        self.username, self.name = T.field("e.g. registrar2"), T.field("e.g. Maria Santos")
        self.password = T.field("At least 6 characters", password=True, can_reveal_password=True)
        self.role = T.dropdown([("staff", "Office staff"), ("admin", "Administrator")], "staff")
        self.office = T.dropdown([(o["id"], o["name"]) for o in offices], offices[0]["id"])
        self.load()

    def create(self, e):
        try:
            self.app.api.create_user(self.username.value.strip(), self.name.value.strip(), self.password.value,
                                     self.role.value, self.office.value)
            for f in (self.username, self.name, self.password):
                f.value = ""
            self.app.toast("Account created.")
            self.load()
        except ApiError as err:
            self.app.toast(err.message, True)

    def remove(self, username):
        try:
            self.app.api.delete_user(username)
            self.app.toast("Account removed.")
            self.load()
        except ApiError as err:
            self.app.toast(err.message, True)

    def load(self):
        try:
            data = self.app.api.users()
        except ApiError as err:
            self.root.controls = [T.muted(err.message)]
            return
        names = {o["id"]: o["name"] for o in self.offices}
        rows = [ft.Row([ft.Column(spacing=0, expand=True, controls=[
            T.text(u["name"], 15, T.W.W_600), T.muted(f"{u['username']} · {u['role']} · {names.get(u['office'], 'All offices')}", 12)]),
            T.danger("Remove", lambda e, n=u["username"]: self.remove(n))]) for u in data["users"]]
        form = T.outlined(ft.Column(spacing=8, controls=[T.h3("Add staff or admin account"),
                                                         T.labeled("Username", self.username),
                                                         T.labeled("Full name", self.name),
                                                         T.labeled("Password", self.password),
                                                         T.labeled("Role", self.role),
                                                         T.labeled("Assigned office", self.office,
                                                                   note="Only used for office staff accounts."),
                                                         ft.Row([T.primary("Create account", self.create)])],
                                                         horizontal_alignment=T.STRETCH))
        listing = T.outlined(ft.Column(spacing=10, controls=[T.h3("Staff and admin accounts"),
                                                             T.muted(f"{data['student_accounts']} student accounts registered."), *rows]))
        self.root.controls = [form, listing]
        if mounted(self.root):
            self.root.update()


def permission_matrix(app):
    try:
        perms = app.api.permissions()
    except ApiError as err:
        return T.muted(err.message)
    head = ft.Row([T.muted("Permission", 12, expand=3), *[T.muted(r, 12, expand=1) for r in ("Student", "Staff", "Admin")]])
    rows = [ft.Row([ft.Column(spacing=0, expand=3, controls=[T.text(p["label"], 14), T.muted(p["permission"], 11)]),
                    *[T.text("Yes" if r in p["roles"] else "—", 14, expand=1) for r in ("student", "staff", "admin")]])
            for p in perms]
    return T.outlined(ft.Column([head, *rows], spacing=10))


def reset_today(app):
    def really(e):
        app.page.pop_dialog()
        try:
            app.api.reset_today()
            app.toast("Today's numbers were cleared.")
            app.refresh_now()
        except ApiError as err:
            app.toast(err.message, True)
    app.page.show_dialog(ft.AlertDialog(
        modal=True, title=ft.Text("Clear today's numbers?"),
        content=ft.Text("Every number issued today will be deleted. This cannot be undone."),
        actions=[ft.TextButton("Cancel", on_click=lambda e: app.page.pop_dialog()),
                 ft.TextButton("Yes, clear them", on_click=really)]))


def build(app):
    try:
        offices = app.api.admin_offices()
        board = {o["id"]: o["issued"] for o in app.api.board()["offices"]}
    except ApiError as err:
        return [T.muted(err.message), back_button(app)]
    return [ClosedBanner(app).box,
            T.h2("Students to accommodate today"),
            T.muted("Set how many numbers each office gives out. When the limit is reached, students can’t get new "
                    "numbers. Cancelled numbers free their slot."),
            ft.Column([office_settings(app, o, board.get(o["id"], 0)) for o in offices], spacing=12),
            T.h2("Today’s report"), ReportPanel(app).box,
            T.h2("Transaction calendar"), CalendarPanel(app, admin=True).root,
            AccountsPanel(app, offices).root,
            T.h2("Permission matrix"), permission_matrix(app),
            ft.Row([T.danger("Clear today’s numbers", lambda e: reset_today(app))]), back_button(app)]
