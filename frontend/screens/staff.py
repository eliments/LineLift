"""Staff view (page 3): serve the office queue. Staff only see their own office."""
import flet as ft

import theme as T
from api import ApiError
from widgets import CalendarPanel, ClosedBanner, Live, back_button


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
            T.text(t["name"] + ("  (walk-in)" if t["walk_in"] else ""), 15), T.muted(t["service"], 13)]), padding=12)
            for t in q["waiting"]] or [T.muted("Nobody is waiting right now.")]
        return ft.Column([T.h2(f"Waiting ({len(q['waiting'])})"), *rows], spacing=8)


def walk_in_card(app, office, panels):
    name = T.field("Student name (optional)", expand=not app.mobile)

    def issue(e):
        try:
            t = app.api.walk_in(office, name.value.strip())
            name.value = ""
            app.toast(f"Walk-in number {t['code']} issued.")
            app.refresh_now()
        except ApiError as err:
            app.toast(err.message, True)
    return T.outlined(ft.Column(spacing=8, controls=[
        T.h3("Issue walk-in number"), T.muted("For students without a phone or internet."),
        T.actions(app.mobile, name, T.navy("Issue number", issue))], horizontal_alignment=T.STRETCH))


def build(app):
    office = app.me["office"]
    title = next((o["name"] for o in app.api.board()["offices"] if o["id"] == office), office)
    serving, waiting = ServingPanel(app, office), WaitingPanel(app, office)
    return [ClosedBanner(app).box, T.h2(f"{title} window"), serving.box, walk_in_card(app, office, (serving, waiting)),
            waiting.box, T.h2("Transaction calendar"), CalendarPanel(app).root, back_button(app)]
