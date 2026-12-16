"""Parts used on several screens: live board, closed-day banner, calendar, Back button."""
import datetime as dt
import json

import flet as ft

import theme as T
from api import ApiError


def mounted(control):
    """True once the control is on screen (asking an unmounted Flet control for its page raises)."""
    try:
        return control.page is not None
    except RuntimeError:
        return False


class Live:
    """A piece of screen that keeps itself up to date from the server.
    It only redraws when the data really changed, so nothing you are typing is disturbed."""

    def __init__(self, app):
        self.app = app
        self.box = ft.Container()
        self._sig = None
        app.live.append(self)
        try:
            self.apply(self.fetch(), force=True)
        except ApiError as e:
            self.box.content = T.muted(e.message)

    def fetch(self):                 # runs off the screen thread
        raise NotImplementedError

    def build(self, data):           # returns the control to show
        raise NotImplementedError

    def apply(self, data, force=False):
        sig = json.dumps(data, sort_keys=True, default=str)
        if sig == self._sig and not force:
            return
        self._sig = sig
        self.box.content = self.build(data)
        if mounted(self.box):
            self.box.update()


def pretty_date(iso, fmt="%A, %B %d"):
    return dt.date.fromisoformat(iso).strftime(fmt).replace(" 0", " ")

def confirm_admin_password(app, title, message, action):
    """Ask the administrator to re-enter their password before a sensitive action."""
    password = T.field(
        "Current administrator password",
        password=True,
        can_reveal_password=True,
    )

    def confirm(e):
        value = password.value or ""

        if not value:
            app.toast("Enter your current password.", True)
            return

        app.page.pop_dialog()
        action(value)

    app.page.show_dialog(ft.AlertDialog(
        modal=True,
        title=ft.Text(title),
        content=ft.Column(
            tight=True,
            controls=[
                ft.Text(message),
                password,
            ],
        ),
        actions=[
            ft.TextButton(
                "Cancel",
                on_click=lambda e: app.page.pop_dialog(),
            ),
            ft.TextButton("Confirm", on_click=confirm),
        ],
    ))


# ---- queue board -----------------------------------------------------------------
def office_card(o):
    full = o["full"]
    return T.outlined(ft.Column(spacing=4, controls=[
        ft.Row([T.h3(o["name"]), T.chip("Full today") if full else ft.Container()],
               alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
        T.muted("Now serving"),
        T.text(o["serving"] or "—", 44, T.W.W_800),
        T.bar(o["issued"] / o["capacity"] if o["capacity"] else 1, T.BAD if full else T.OK),
        T.muted(f"{o['issued']} of {o['capacity']} numbers issued · {o['waiting']} waiting")]))


class Board(Live):
    def fetch(self):
        return self.app.api.board()

    def build(self, data):
        return ft.Column([office_card(o) for o in data["offices"]], spacing=12)


class ClosedBanner(Live):
    def fetch(self):
        return self.app.api.board()["today"]

    def build(self, today):
        if not today["closed"]:
            return ft.Container()
        return T.alert(f"No transactions today ({today['reason']}). "
                       f"Offices are open again on {pretty_date(today['next_open'])}.")


# ---- calendar --------------------------------------------------------------------
class CalendarPanel:
    """Transaction days card on top, month calendar below. Admins can also add/remove closures."""

    def __init__(self, app, admin=False):
        self.app, self.admin = app, admin
        try:
            today = dt.date.fromisoformat(app.api.board()["today"]["date"])
        except Exception:
            today = dt.date.today()
        self.today_iso, self.year, self.month = today.isoformat(), today.year, today.month
        self.root = ft.Column(spacing=14)
        self.date_box = T.field("2026-12-26", width=190)
        self.name_box = T.field("e.g. Foundation Day")
        self.load()

    def load(self):
        try:
            self.root.controls = self.build(self.app.api.calendar(self.year, self.month))
        except ApiError as e:
            self.root.controls = [T.muted(e.message)]
        if mounted(self.root):
            self.root.update()

    def move(self, delta):
        index = self.year * 12 + self.month - 1 + delta
        self.year, self.month = index // 12, index % 12 + 1
        self.load()

    def pick_date(self, e):
        def chosen(ev):
            if ev.control.value:
                self.date_box.value = ev.control.value.date().isoformat()
                self.date_box.update()
        self.app.page.show_dialog(ft.DatePicker(on_change=chosen))


    def add(self, e):
        date_iso = self.date_box.value.strip()
        name = self.name_box.value.strip()

        if not date_iso or not name:
            self.app.toast("Enter a date and reason.", True)
            return

        def perform(current_password):
            try:
                self.app.api.add_closure(date_iso, name, current_password)
                self.date_box.value = ""
                self.name_box.value = ""
                self.app.toast("Closure added.")
                self.app.refresh_now()
                self.load()
            except ApiError as err:
                self.app.toast(err.message, True)

        confirm_admin_password(
            self.app,
            "Confirm closure",
            "Re-enter your administrator password to add this closed day.",
            perform,
        )



    def remove(self, date_iso):
        def perform(current_password):
            try:
                self.app.api.remove_closure(date_iso, current_password)
                self.app.toast("Closure removed.")
                self.app.refresh_now()
                self.load()
            except ApiError as err:
                self.app.toast(err.message, True)

        confirm_admin_password(
            self.app,
            "Confirm closure removal",
            f"Re-enter your administrator password to remove the closure on {date_iso}.",
            perform,
        )


    def build(self, month):
        title = dt.date(self.year, self.month, 1).strftime("%B %Y")
        cell_h = 38 if self.app.mobile else 46
        weeks, row = [], [ft.Container(expand=1) for _ in range((month["days"][0]["weekday"] + 1) % 7)]
        for d in month["days"]:
            shut = d["closed"]
            row.append(ft.Container(
                expand=1, height=cell_h, border_radius=8, alignment=ft.Alignment.CENTER,
                bgcolor=T.SHUT_BG if shut else T.OPEN_BG,
                border=ft.Border.all(2, T.WHITE) if d["date"] == self.today_iso else None,
                tooltip=d["reason"] or "Open",
                content=T.text(str(d["day"]), 15, T.W.W_600, T.SHUT_FG if shut else T.OPEN_FG)))
            if len(row) == 7:
                weeks.append(row)
                row = []
        if row:
            weeks.append(row + [ft.Container(expand=1) for _ in range(7 - len(row))])
        grid = [ft.Row([T.muted(x, 12, text_align=ft.TextAlign.CENTER, expand=1)
                        for x in ("Su", "Mo", "Tu", "We", "Th", "Fr", "Sa")], spacing=4)]
        grid += [ft.Row(w, spacing=4) for w in weeks]

        legend = ft.Row([self._swatch(T.OPEN_BG, "Open"), self._swatch(T.SHUT_BG, "No transactions")], spacing=16)
        listing = [ft.Row([T.text(f"{pretty_date(c['date'], '%a, %b %d')} · {c['name']}", 14, expand=True),
                           T.danger("Remove", lambda e, d=c["date"]: self.remove(d)) if self.admin else ft.Container()])
                   for c in month["closures"]] or [T.muted("No holidays this month.")]
        details = [T.h3("Transaction days"), legend,
                   T.muted("There are no transactions on Saturdays, Sundays and holidays."),
                   T.h3("Closed this month"), *listing]
        if self.admin:
            details += [T.h3("Add a closed day"),
                        ft.Row([T.labeled("Date (YYYY-MM-DD)", self.date_box), T.ghost("Pick date", self.pick_date)],
                               vertical_alignment=ft.CrossAxisAlignment.END),
                        T.labeled("Reason", self.name_box), ft.Row([T.primary("Add closure", self.add)])]
        nav = ft.Row([ft.IconButton(icon=ft.Icons.CHEVRON_LEFT, icon_color=T.WHITE, on_click=lambda e: self.move(-1)),
                      T.h3(title),
                      ft.IconButton(icon=ft.Icons.CHEVRON_RIGHT, icon_color=T.WHITE, on_click=lambda e: self.move(1))],
                     alignment=ft.MainAxisAlignment.SPACE_BETWEEN)
        return [T.outlined(ft.Column(details, spacing=8, horizontal_alignment=T.STRETCH)), T.outlined(ft.Column([nav, *grid], spacing=6))]

    @staticmethod
    def _swatch(color, label):
        return ft.Row([ft.Container(width=14, height=14, border_radius=3, bgcolor=color), T.text(label, 14)],
                      spacing=6, tight=True)


def back_button(app):
    return ft.Row([T.ghost("‹ Back", lambda e: app.back())], alignment=ft.MainAxisAlignment.CENTER)
