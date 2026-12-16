"""Student view (page 3): get a number, watch your turn, cancel, see the board and calendar."""
import flet as ft

from .. import theme as T
from ..api import ApiError
from ..widgets import Board, CalendarPanel, ClosedBanner, Live, back_button, mounted, pretty_date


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
            ft.Row([T.chip(status), *([T.chip(f"Appointment {t['slot_time']}", T.PINK)] if t["appointment"] else []),
                    T.text(f"{t['ahead']} ahead · about {t['estimated_wait_minutes']} min" if waiting else "",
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
                T.labeled("Service", ft.Row([T.dropdown([(s, s) for s in o["services"]], self.chosen[o["id"]],
                                                        on_select=picked, expand=True)])),
                ft.Row([T.primary("Get number", lambda e, oid=o["id"]: self.get_number(oid), disabled=closed or o["full"])])])))
        return ft.Column([T.h2("Get a number"), *cards], spacing=12)

    def get_number(self, office_id):
        try:
            t = self.app.api.get_number(office_id, self.chosen[office_id])
            self.app.toast(f"Your number is {t['code']}")
            self.reload()
        except ApiError as e:
            self.app.toast(e.message, True)


STATUS_CHIPS = {"booked": ("Booked", T.GOLD, T.DEEP), "checked_in": ("Checked in", "#2E9E6B", T.WHITE),
                "missed": ("Missed", "#B3261E", T.WHITE), "closed": ("Office closed", "#B3261E", T.WHITE)}


class BookingPanel:
    """Pick an office, service, day and time, then book. Not a live part, so your choices are never lost."""

    def __init__(self, app):
        self.app, self.root = app, ft.Column(spacing=12)
        self.offices = app.api.board()["offices"]
        self.office, self.service = self.offices[0]["id"], self.offices[0]["services"][0]
        self.days = app.api.booking_days()
        self.day = self.days[0]["date"] if self.days else None
        self.time, self.slots, self.note = None, [], ""
        self.load_slots()

    def current(self):
        return next(o for o in self.offices if o["id"] == self.office)

    def load_slots(self):
        self.time, self.slots, self.note = None, [], ""
        try:
            if self.day:
                self.slots = self.app.api.slots(self.office, self.day)["slots"]
        except ApiError as e:
            self.note = e.message
        self.draw()

    def pick_office(self, e):
        self.office = e.control.value
        self.service = self.current()["services"][0]
        self.load_slots()

    def pick_service(self, e):
        self.service = e.control.value
        self.draw()

    def pick_day(self, e):
        self.day = e.control.value
        self.load_slots()

    def pick_time(self, time_text):
        self.time = time_text
        self.draw()

    def book(self, e):
        try:
            a = self.app.api.book(self.office, self.day, self.time, self.service)
            self.app.toast(f"Booked for {pretty_date(a['date'], '%a, %b %d')} at {a['time']}.")
            self.app.refresh_now()
        except ApiError as err:
            self.app.toast(err.message, True)
        self.load_slots()

    def slot_cell(self, s):
        chosen, ok = s["time"] == self.time, s["bookable"]
        fg = T.DEEP if chosen else T.WHITE
        return ft.Container(
            expand=1, height=60, border_radius=8, alignment=ft.Alignment.CENTER, opacity=1 if ok else 0.35,
            bgcolor=T.GOLD if chosen else T.a(T.WHITE, 0.08), border=ft.Border.all(1, T.a(T.WHITE, 0.5)),
            on_click=(lambda e, t=s["time"]: self.pick_time(t)) if ok else None, ink=ok,
            content=ft.Column(tight=True, spacing=0, alignment=ft.MainAxisAlignment.CENTER,
                              horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                              controls=[T.text(s["label"], 15, T.W.W_700, fg),
                                        T.text(f"{s['left']} left" if s["left"] else "Full", 12, None, fg)]))

    def draw(self):
        per = 3 if self.app.mobile else 4
        rows = [ft.Row([self.slot_cell(s) for s in self.slots[i:i + per]]
                       + [ft.Container(expand=1)] * (per - len(self.slots[i:i + per])), spacing=8)
                for i in range(0, len(self.slots), per)]
        if not rows:
            rows = [T.muted(self.note or "No times are available. Try another day.")]
        day_label = next((d["label"] for d in self.days if d["date"] == self.day), "")
        slot = next((s for s in self.slots if s["time"] == self.time), None)
        summary = (T.text(f"{self.current()['name']} · {self.service} · {day_label} at {slot['label']}", 15, T.W.W_700, T.GOLD)
                   if slot else T.muted("Choose a time to continue."))
        office = self.current()
        self.root.controls = [T.outlined(ft.Column(spacing=12, horizontal_alignment=T.STRETCH, controls=[
            T.muted("Choose the day and time you want to be served. On that day, check in from "
                    "15 minutes before your time and you will be served first.", 14),
            T.labeled("Office", ft.Row([T.dropdown([(o["id"], o["name"]) for o in self.offices], self.office,
                                                   on_select=self.pick_office, expand=True)])),
            T.labeled("Service", ft.Row([T.dropdown([(s, s) for s in office["services"]], self.service,
                                                    on_select=self.pick_service, expand=True)])),
            T.labeled("Day", ft.Row([T.dropdown([(d["date"], d["label"]) for d in self.days], self.day,
                                                on_select=self.pick_day, expand=True)])),
            T.labeled("Time", ft.Column(rows, spacing=8)),
            summary,
            ft.Row([T.primary("Book appointment", self.book, disabled=slot is None)])]))]
        if mounted(self.root):
            self.root.update()


class MyAppointments(Live):
    def fetch(self):
        return self.app.api.my_appointments()

    def act(self, fn, *args, done=None):
        try:
            result = fn(*args)
            if done:
                self.app.toast(done(result))
            self.app.refresh_now()
        except ApiError as e:
            self.app.toast(e.message, True)

    def build(self, rows):
        if not rows:
            return T.muted("You have no upcoming appointments.")
        api, cards = self.app.api, []
        for a in rows:
            label, bg, fg = STATUS_CHIPS.get(a["status"], (a["status"], T.GOLD, T.DEEP))
            extra = []
            if a["status"] == "booked" and not a["can_check_in"]:
                extra.append(T.muted(f"Check-in opens at {a['check_in_opens']} on the day.", 13))
            if a["status"] == "checked_in" and a.get("ticket_code"):
                extra.append(T.text(f"Your number: {a['ticket_code']}", 15, T.W.W_700, T.GOLD))
            buttons = []
            if a["can_check_in"]:
                buttons.append(T.primary("Check in now", lambda e, i=a["id"]: self.act(
                    api.check_in, i, done=lambda r: f"You're checked in. Your number is {r['ticket']['code']}.")))
            if a["can_cancel"]:
                buttons.append(T.danger("Cancel appointment", lambda e, i=a["id"]: self.act(
                    api.cancel_appointment, i, done=lambda r: "Appointment cancelled.")))
            cards.append(T.outlined(ft.Column(spacing=6, horizontal_alignment=T.STRETCH, controls=[
                ft.Row([T.h3(a["office_name"]), T.chip(label, bg, fg)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
                T.text(a["service"], 15),
                T.text(f"{pretty_date(a['date'], '%A, %B %d')} at {a['time']}", 15, T.W.W_600, T.PINK),
                *extra, *([T.actions(self.app.mobile, *buttons)] if buttons else [])]), padding=14))
        return ft.Column(cards, spacing=10)


def build(app):
    return [ClosedBanner(app).box, ft.Row([T.text(f"Hi, {app.me['name']} ({app.me['username']})", 15)]),
            TicketPanel(app).box, T.h2("Book an appointment"), BookingPanel(app).root,
            T.h2("Your appointments"), MyAppointments(app).box, T.h2("Live queue board"), Board(app).box,
            T.h2("Transaction calendar"), CalendarPanel(app).root, back_button(app)]
