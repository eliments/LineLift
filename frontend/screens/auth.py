"""Sign-in / register page (page 2). Signed-in users see a "You're signed in" card instead."""
import flet as ft

import config
import theme as T
from api import ApiError
from widgets import Board, CalendarPanel, back_button


def build(app):
    return [login_card(app), T.h2("Live queue board"), Board(app).box, T.h2("Transaction calendar"),
            CalendarPanel(app).root, back_button(app)]


def login_card(app):
    width = min(440, (app.page.width or 1000) - 60)
    if app.me:
        return ft.Row([T.gradient_card(ft.Column(spacing=10, controls=[
            T.text("You’re signed in", 22, T.W.W_700, T.DEEP),
            T.text(f"{app.me['name']} · {app.me['role']}", 15, color=T.DEEP),
            T.actions(app.mobile, T.primary("Continue", lambda e: app.go("main")),
                      T.ghost("Sign out", lambda e: app.sign_out(), T.DEEP))], horizontal_alignment=T.STRETCH), width=width)], alignment=ft.MainAxisAlignment.CENTER)

    signup = app.auth_mode == "up"
    name = T.field("Your full name")
    user = T.field("e.g. 2412345" if signup else "Student ID or staff username")
    password = T.field("Your password", password=True, can_reveal_password=True)

    def submit(e):
        try:
            if signup:
                if not name.value.strip():
                    raise ApiError("Please type your full name.", "bad_request")
                me = app.api.register(user.value.strip().lower(), name.value.strip(), password.value)
            else:
                me = app.api.login(user.value.strip().lower(), password.value)
        except ApiError as err:
            app.toast(err.message, True)
            return
        app.sign_in(me)

    password.on_submit = submit
    toggle = lambda e: (setattr(app, "auth_mode", "in" if signup else "up"), app.render())
    note = ("Registration always creates a student account. Staff and admin accounts are made by an administrator. "
            "We only keep your name and ID to run the queue, as required by the Data Privacy Act of 2012.")
    rows = [T.text("Create your student account" if signup else "Sign in to LineLift", 22, T.W.W_700, T.DEEP),
            T.text("Skip the guard house line. Get your number and watch the queue from your phone.", 14, color=T.DEEP),
            *([T.labeled("Full name", name, T.DEEP)] if signup else []),
            T.labeled("Student ID" if signup else "Username or student ID", user, T.DEEP),
            T.labeled("Password", password, T.DEEP),
            T.actions(app.mobile, T.primary("Create account" if signup else "Sign in", submit),
                      T.ghost("I have an account" if signup else "Register as a student", toggle, T.DEEP)),
            T.text(note, 13, color=T.DEEP)]
    if config.SHOW_DEMO:
        rows.append(T.text("Demo accounts: admin / admin123, registrar / staff123 (also cashier, idvalidation), "
                           "2412345 / student123.", 13, color=T.DEEP))
    return ft.Row([T.gradient_card(ft.Column(rows, spacing=10, horizontal_alignment=T.STRETCH), width=width)], alignment=ft.MainAxisAlignment.CENTER)
