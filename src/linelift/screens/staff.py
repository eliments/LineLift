"""Staff view (page 3): serve the office queue. Staff only see their own office."""
import flet as ft

from .. import theme as T
from ..api import ApiError
from ..widgets import CalendarPanel, ClosedBanner, Live, back_button


class ServingPanel(Live):
    def __init__(self, app, office):
        self.office = office
        super().__init__(app)

    def fetch(self):
        return {"q": self.app.api.office_queue(self.office), "today": self.app.api.board()["today"]}

    def act(self, fn, *args):
        try:
            fn(*args)
            self.app.refresh_now()
        except ApiError as e:
            self.app.toast(e.message, True)

    def build(self, d):
        s, closed, o = d["q"]["serving"], d["today"]["closed"], self.office
        api = self.app.api
        return T.outlined(ft.Column(spacing=6, controls=[
            T.muted("Now serving"), T.text(s["code"] if s else "—", 44, T.W.W_800),
            T.muted(f"{s['name']} · {s['service']}" if s else "Press Call next to begin."),
            T.actions(self.app.mobile,
                      T.primary("Call next", lambda e: self.act(api.call_next, o), disabled=bool(s) or closed),
                      T.navy("Mark done", lambda e: self.act(api.complete, o, "done"), disabled=not s),
                      T.danger("No-show", lambda e: self.act(api.complete, o, "no_show"), disabled=not s))],
            horizontal_alignment=T.STRETCH))


class WaitingPanel(Live):
    def __init__(self, app, office):
        self.office = office
        super().__init__(app)

    def fetch(self):
        return self.app.api.office_queue(self.office)

    def build(self, q):
        rows = [T.outlined(ft.Column(spacing=2, controls=[
            ft.Row([T.text(t["code"], 17, T.W.W_800), T.text(f"{t['waited_minutes']} min", 14, color=T.SOFT)],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            T.text(t["name"] + ("  (walk-in)" if t["walk_in"] else ""), 15), T.muted(t["service"], 13),
            *([ft.Row([T.chip(f"Appointment {t['slot_time']}", T.PINK)])] if t["appointment"] else [])]), padding=12)
            for t in q["waiting"]] or [T.muted("Nobody is waiting right now.")]
        return ft.Column([T.h2(f"Waiting ({len(q['waiting'])})"), *rows], spacing=8)


def walk_in_card(app, office):
    services = next((o["services"] for o in app.api.board()["offices"] if o["id"] == office), [])
    name = T.field("Student's name")
    service = T.dropdown([(x, x) for x in services], None, hint="Choose a service", expand=True)

    def issue(e):
        if not service.value:
            app.toast("Choose the service the student wants.", True)
            return
        try:
            t = app.api.walk_in(office, name.value.strip(), service.value)
            name.value, service.value = "", None
            app.toast(f"Walk-in number {t['code']} issued for {t['service']}.")
            app.refresh_now()
            name.update()
            service.update()
        except ApiError as err:
            app.toast(err.message, True)
    return T.outlined(ft.Column(spacing=10, horizontal_alignment=T.STRETCH, controls=[
        T.h3("Issue walk-in number"),
        T.muted("For students without a phone or internet. Ask the student what they need first."),
        T.labeled("Student name (optional)", name),
        T.labeled("Service the student wants", ft.Row([service])),
        ft.Row([T.navy("Issue number", issue)])]))


class AppointmentsPanel(Live):
    """Today's appointments for this office (who booked which time, and who has checked in)."""

    def __init__(self, app, office):
        self.office = office
        super().__init__(app)

    def fetch(self):
        return self.app.api.office_appointments(self.office)

    def build(self, rows):
        chips = {"booked": ("Booked", T.GOLD, T.DEEP), "checked_in": ("Checked in", "#2E9E6B", T.WHITE),
                 "missed": ("Missed", "#B3261E", T.WHITE), "closed": ("Closed", "#B3261E", T.WHITE)}
        items = [T.outlined(ft.Column(spacing=2, controls=[
            ft.Row([T.text(a["time"], 17, T.W.W_800), T.chip(*chips.get(a["status"], (a["status"], T.GOLD, T.DEEP)))],
                   alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            T.text(a["name"], 15), T.muted(a["service"], 13)]), padding=12) for a in rows] \
            or [T.muted("No appointments today.")]
        return ft.Column([T.h2(f"Today's appointments ({len(rows)})"), *items], spacing=8)


def build(app):
    office = app.me["office"]
    title = next((o["name"] for o in app.api.board()["offices"] if o["id"] == office), office)
    serving, waiting = ServingPanel(app, office), WaitingPanel(app, office)
    return [ClosedBanner(app).box, T.h2(f"{title} window"), serving.box, walk_in_card(app, office),
            waiting.box, AppointmentsPanel(app, office).box, T.h2("Transaction calendar"),
            CalendarPanel(app).root, back_button(app)]
