"""Sign-in / register page (page 2). Signed-in users see a "You're signed in" card instead."""
import asyncio
import math
import time

import flet as ft

from .. import config
from .. import theme as T
from ..api import ApiError
from ..widgets import Board, CalendarPanel, back_button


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
    user = T.field("e.g. 2412345" if signup else "Student ID or staff username",
                   value=None if signup else (app.new_account or None))
    app.new_account = ""
    password = T.field("Your password", password=True, can_reveal_password=True)

    def seconds_locked():
        return max(0, math.ceil(app.login_lock_until - time.monotonic()))

    async def countdown():
        """After 5 wrong passwords the button stays off for the lock time and counts down."""
        try:
            while seconds_locked() > 0:
                button.content, button.disabled, button.opacity = f"Try again in {seconds_locked()}s", True, 0.4
                button.update()
                await asyncio.sleep(0.5)
            button.content, button.disabled, button.opacity = "Sign in", False, 1
            button.update()
        except Exception:  # noqa: BLE001, S110  # nosec B110        # the screen was changed while counting: nothing left to update
            pass

    def lock(seconds):
        app.login_lock_until = time.monotonic() + seconds
        app.page.run_task(countdown)

    def submit(e):
        if not signup and seconds_locked() > 0:      # the server refuses too, this just saves the trip
            app.toast(f"Too many wrong attempts. Please wait {seconds_locked()} seconds.", True)
            return
        try:
            if signup:
                if not name.value.strip():
                    raise ApiError("Please type your full name.", "bad_request")
                made = app.api.register(user.value.strip().lower(), name.value.strip(), password.value)
                # Account created. Do NOT sign in: go back to the sign-in form so they log in themselves.
                app.auth_mode, app.new_account = "in", made["username"]
                app.render()
                app.toast("Account created. Please sign in with your new account.")
                return
            else:
                me = app.api.login(user.value.strip().lower(), password.value)
        except ApiError as err:
            if not signup and err.retry_after:
                lock(err.retry_after)
            app.toast(err.message, True)
            return
        app.login_lock_until = 0
        app.sign_in(me)

    password.on_submit = submit
    button = T.primary("Create account" if signup else "Sign in", submit)
    if not signup and seconds_locked() > 0:          # the screen was redrawn during a lockout: keep counting
        app.page.run_task(countdown)
    toggle = lambda e: (setattr(app, "auth_mode", "in" if signup else "up"), app.render())
    note = ("Registration always creates a student account. Staff and admin accounts are made by an administrator. "
            "We only keep your name and ID to run the queue, as required by the Data Privacy Act of 2012.")
    rows = [T.text("Create your student account" if signup else "Sign in to LineLift", 22, T.W.W_700, T.DEEP),
            T.text("Skip the guard house line. Get your number and watch the queue from your phone.", 14, color=T.DEEP),
            *([T.labeled("Full name", name, T.DEEP)] if signup else []),
            T.labeled("Student ID" if signup else "Username or student ID", user, T.DEEP),
            T.labeled("Password", password, T.DEEP),
            T.actions(app.mobile, button,
                      T.ghost("I have an account" if signup else "Register as a student", toggle, T.DEEP)),
            T.text(note, 13, color=T.DEEP)]
    if config.SHOW_DEMO:
        rows.append(T.text("Demo accounts: admin / admin123, registrar / staff123 (also cashier, idvalidation), "
                           "2412345 / student123.", 13, color=T.DEEP))
    return ft.Row([T.gradient_card(ft.Column(rows, spacing=10, horizontal_alignment=T.STRETCH), width=width)], alignment=ft.MainAxisAlignment.CENTER)
