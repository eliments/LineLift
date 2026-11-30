"""Student view (page 3): get a number, watch your turn, cancel, see the board and calendar."""
import flet as ft

import theme as T
from api import ApiError
from widgets import Board, CalendarPanel, ClosedBanner, Live, back_button


class TicketPanel(Live):
    """Shows the student's active number, or the offices to get one from."""

    def __init__(self, app):
        self.chosen = {}                       # remembers the service picked for each office
        super().__init__(app)

    def fetch(self):
        return {"ticket": self.app.api.my_ticket(), "board": self.app.api.board()}

    def build(self, data):
        return self.ticket_card(data["ticket"]) if data["ticket"] else self.office_cards(data["board"])

    def reload(self):
        self.app.api.invalidate()
        self.apply(self.fetch(), force=True)
        self.app.refresh_now()

    # ---- an active number ----------------------------------------------------------
    def ticket_card(self, t):
        mobile = self.app.mobile
        waiting = t["status"] == "waiting"
        status = "Being served" if t["your_turn"] else "Waiting"
        info = ft.Column(spacing=6, expand=not mobile, controls=[
            T.text(t["office_name"], 18, T.W.W_700, T.INK), T.text(t["service"], 15, color=T.INK),
            T.muted(f"Bring: {t['bring']}", 13, T.NAVY),
            ft.Row([T.chip(status), T.text(f"{t['ahead']} ahead · about {t['estimated_wait_minutes']} min" if waiting else "",
                                           14, color=T.INK, expand=True)]),
            T.muted(f"Now serving: {t['now_serving'] or 'nobody yet'}", 14, T.NAVY),
            T.danger("Cancel my number", lambda e: self.cancel(t["id"]), disabled=not waiting, color="#B3261E")])
        number = ft.Container(
            bgcolor=T.NAVY, padding=20, alignment=ft.Alignment.CENTER, width=None if mobile else 230,
            content=ft.Column([T.text("Your number", 13), T.text(t["code"], 32, T.W.W_800, no_wrap=True)], tight=True,
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER))
        stub = ft.Container(
            border=ft.Border.all(2, T.NAVY), border_radius=14, bgcolor=T.WHITE, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=(ft.Column if mobile else ft.Row)(spacing=0, controls=[ft.Container(info, padding=18, expand=not mobile), number]))
        alert = []
        if t["your_turn"]:
            alert = [T.alert(f"It’s your turn. Please go to the {t['office_name']} window now.")]
        elif t["near"]:
            ahead = t["ahead"]
            alert = [T.alert("You’re next! Please head to the office." if ahead == 0 else
                             f"Almost there: {ahead} {'person is' if ahead == 1 else 'people are'} ahead of you. Head to the office.")]
        return ft.Column([*alert, T.h2("Your number"), stub], spacing=12)

    def cancel(self, ticket_id):
        try:
            self.app.api.cancel_number(ticket_id)
            self.app.toast("Number cancelled. The slot is open again.")
            self.reload()
        except ApiError as e:
            self.app.toast(e.message, True)

    # ---- no active number: pick an office --------------------------------------------
    def office_cards(self, board):
        closed = board["today"]["closed"]
        cards = []
        for o in board["offices"]:
            self.chosen.setdefault(o["id"], o["services"][0])

            def picked(e, oid=o["id"]):
                self.chosen[oid] = e.control.value

            cards.append(T.outlined(ft.Column(spacing=8, horizontal_alignment=T.STRETCH, controls=[
                T.h3(o["name"]),
                T.muted("Full today" if o["full"] else f"{o['slots_left']} numbers left · about {o['avg_minutes']} min each"),
                ft.Row([T.dropdown("Service", [(s, s) for s in o["services"]], self.chosen[o["id"]], on_select=picked,
                                   expand=True)]),
                ft.Row([T.primary("Get number", lambda e, oid=o["id"]: self.get_number(oid), disabled=closed or o["full"])])])))
        return ft.Column([T.h2("Get a number"), *cards], spacing=12)

    def get_number(self, office_id):
        try:
            t = self.app.api.get_number(office_id, self.chosen[office_id])
            self.app.toast(f"Your number is {t['code']}")
            self.reload()
        except ApiError as e:
            self.app.toast(e.message, True)


def build(app):
    return [ClosedBanner(app).box, ft.Row([T.text(f"Hi, {app.me['name']} ({app.me['username']})", 15)]),
            TicketPanel(app).box, T.h2("Live queue board"), Board(app).box,
            T.h2("Transaction calendar"), CalendarPanel(app).root, back_button(app)]
