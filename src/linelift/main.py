"""LineLift (Flet app). Run:  python main.py      (the Flask backend must be running)"""
import asyncio
import os

import flet as ft

from . import config
from . import theme as T
from .api import Api, ApiError
from .screens import admin, auth, home, splash, staff, student
from .views import about

FOOTER = ("© 2026 LineLift • Developed by Carla Eloisa Relorcasa, Joseph Ryan Peñaflor and Dean Victor Flores")
MARGIN = 12   # gap between the window edge and the outlined frame


class App:
    def __init__(self, page: ft.Page):
        self.page, self.api = page, Api()
        self.me = None                 # the signed-in account (None when signed out)
        self.hist = ["home"]           # pages visited; Back pops this: home -> login -> main
        self.live = []                 # parts of the current screen that refresh themselves
        self.auth_mode = "in"          # "in" = sign in, "up" = register
        self.new_account = ""          # username just registered: pre-filled on the sign-in form
        self.login_lock_until = 0      # time.monotonic() when the sign-in lockout (5 wrong passwords) ends
        self._mobile = self.mobile

        page.title = "LineLift"
        page.padding = 0
        page.theme_mode = ft.ThemeMode.LIGHT
        page.on_resize = self.on_resize

        self.header = ft.Column(horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6)
        self.content = ft.Column(spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.holder = ft.Container(content=self.content, width=self.content_width(), padding=ft.Padding.only(bottom=24))
        self.top = ft.Container(content=ft.Column([self.header, self.holder], spacing=14,
                                                  horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                                min_height=self.min_height(), padding=ft.Padding.only(top=16))
        footer = ft.Container(content=ft.Row(wrap=True, spacing=8, alignment=ft.MainAxisAlignment.CENTER, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[T.text(FOOTER, 13, color=T.a(T.WHITE, 0.78), text_align=ft.TextAlign.CENTER), ft.TextButton(content=T.text("About", 13, T.W.W_600, color="#90CAF9"), on_click=lambda _: self.go("about") if self.hist[-1] != "about" else None)]), padding=16, border=ft.Border.only(top=ft.BorderSide(1, T.a(T.WHITE, 0.16))), alignment=ft.Alignment.CENTER)
        frame = ft.Container(
            expand=True, margin=MARGIN, border=ft.Border.all(1.5, T.a(T.WHITE, 0.4)), border_radius=18,
            bgcolor=T.a("#010A32", 0.28), clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            content=ft.Column([self.top, footer], scroll=ft.ScrollMode.AUTO, spacing=0, expand=True,
                              horizontal_alignment=ft.CrossAxisAlignment.STRETCH))
        glow = lambda color, center: ft.Container(expand=True, gradient=ft.RadialGradient(
            center=center, radius=0.9, colors=[T.a(color, 0.62), T.a(color, 0.0)]))
        self.root = ft.Container(
            expand=True, gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT,
                                                    colors=["#010E43", "#02113A", "#00063A"]),
            content=ft.Stack(expand=True, controls=[glow("#C47A4E", ft.Alignment(-1.1, 0.0)),
                                                    glow("#1473B7", ft.Alignment(1.1, -1.1)), frame]))
        page.add(self.root)
        self.render()
        page.run_task(self.poll)

    # ---- screen size -------------------------------------------------------------------
    @property
    def mobile(self):
        return (self.page.width or 1000) < 640

    def content_width(self):
        return min(1080, (self.page.width or 1000) - 2 * MARGIN - (28 if self.mobile else 56))

    def min_height(self):
        return max(320, (self.page.height or 800) - 2 * MARGIN - (100 if self.mobile else 64))

    def on_resize(self, e):
        self.holder.width, self.top.min_height = self.content_width(), self.min_height()
        if self.mobile != self._mobile:
            self._mobile = self.mobile
            self.render()
        else:
            self.page.update()

    # ---- navigation --------------------------------------------------------------------
    def go(self, name):
        self.hist.append(name)
        self.render()

    def back(self):
        if len(self.hist) > 1:
            self.hist.pop()
        self.render()

    def start(self):
        self.page.run_task(self.splash_flow)

    async def splash_flow(self):
        view, mark, word = splash.build(self)
        self.page.clean()
        self.page.add(view)
        await asyncio.sleep(0.15)
        mark.offset, word.offset = ft.Offset(0, 0), ft.Offset(0, 0)
        self.page.update()
        await asyncio.sleep(1.9)
        self.hist = ["home", "login", "main"] if self.me else ["home", "login"]
        self.page.clean()
        self.page.add(self.root)
        self.render()

    def sign_in(self, user):
        self.me, self.hist = user, ["home", "login", "main"]
        self.render()

    def sign_out(self):
        try:
            self.api.logout()
        except ApiError:
            self.api.token = None
        self.me, self.hist, self.auth_mode = None, ["home", "login"], "in"
        self.render()

    # ---- drawing -----------------------------------------------------------------------
    def render(self):
        self.live.clear()
        page = self.hist[-1]
        controls = [ft.Image(src="logo-cspc.png", width=96, height=96, fit=ft.BoxFit.CONTAIN)]
        if page != "home":
            controls.append(T.text("LineLift", 30 if self.mobile else 34, T.W.W_800))
            if self.me:
                label = f"{self.me['name']} · {self.me['role']}"
                parts = [ft.Container(content=T.text(label, 14), padding=ft.Padding.symmetric(horizontal=14, vertical=6),
                                      border_radius=99, bgcolor=T.a(T.WHITE, 0.14)),
                         ft.TextButton(content=T.text("Sign out", 14, T.W.W_600), on_click=lambda e: self.sign_out())]
                if self.mobile:
                    controls.append(ft.Column(parts, spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER))
                else:
                    controls.append(ft.Row(parts, spacing=6, alignment=ft.MainAxisAlignment.CENTER,
                                           vertical_alignment=ft.CrossAxisAlignment.CENTER))
        self.header.controls = controls
        try:
            if page == "home":
                self.content.controls = home.build(self)
            elif page == "about":
                self.content.controls = about.build(self)
            elif page == "login" or not self.me:
                self.content.controls = auth.build(self)
            else:
                screen = {"student": student, "staff": staff, "admin": admin}[self.me["role"]]
                self.content.controls = screen.build(self)
        except ApiError as e:
            self.content.controls = [T.muted(e.message), T.ghost("Try again", lambda ev: self.render())]
        self.page.update()

    def toast(self, message, error=False):
        self.page.show_dialog(ft.SnackBar(content=ft.Text(message, color=T.DEEP if not error else T.WHITE),
                                          bgcolor="#B3261E" if error else T.WHITE, duration=3000))

    # ---- live updates --------------------------------------------------------------------
    def refresh_now(self):
        """Redraw every live part right away (after an action)."""
        self.api.invalidate()
        for part in list(self.live):
            try:
                part.apply(part.fetch())
            except Exception:  # noqa: BLE001, S110  # nosec B110
                pass

    async def poll(self):
        while True:
            await asyncio.sleep(config.POLL_SECONDS)
            if self.hist[-1] == "home":
                continue
            for part in list(self.live):
                try:
                    part.apply(await asyncio.to_thread(part.fetch))
                except ApiError as e:
                    if e.status == 401 and self.me:           # the login expired
                        self.api.token = None
                        self.me, self.hist = None, ["home", "login"]
                        self.render()
                        self.toast("Your session expired. Please sign in again.", True)
                        break
                except Exception:  # noqa: BLE001, S110  # nosec B110
                    pass


def main(page: ft.Page):
    App(page)


if __name__ == "__main__":
    assets = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
    if config.VIEW == "web":
        ft.run(main, assets_dir=assets, view=ft.AppView.WEB_BROWSER, port=config.PORT)
    else:
        ft.run(main, assets_dir=assets)
