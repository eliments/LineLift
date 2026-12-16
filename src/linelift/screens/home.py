"""Dashboard: logo, Get Started, preview text and the development team."""
import flet as ft

from .. import theme as T

TEAM = [  # name, developer number, role, what they do, email, photo
    ("Carla Eloisa Relorcasa", "Developer 1", "UI / Frontend Developer",
     "Designs and builds the screens and the user experience.", "carelorcasa@my.cspc.edu.ph", "carla.jpg"),
    ("Joseph Ryan Peñaflor", "Developer 2", "Backend Developer",
     "Builds the Flask API, access control (RBAC) and the queue and appointment rules.",
     "jopenaflor@my.cspc.edu.ph", "joseph.jpg"),
    ("Dean Victor Flores", "Developer 3", "Database Developer",
     "Designs and connects the database that stores the system's data.", "deflores@my.cspc.edu.ph", "dean.jpg"),
]


def member(name, number, role, duty, email, photo, mobile):
    w, h = (80, 107) if mobile else (132, 176)
    return ft.Container(
        padding=ft.Padding.symmetric(horizontal=10 if mobile else 14, vertical=8 if mobile else 10),
        border=ft.Border.all(1, T.a(T.WHITE, 0.2)), border_radius=12, bgcolor=T.a(T.WHITE, 0.07),
        content=ft.Row(spacing=12 if mobile else 16, controls=[
            ft.Image(src=photo, width=w, height=h, fit=ft.BoxFit.CONTAIN, border_radius=ft.BorderRadius.all(10)),
            ft.Column(spacing=3, expand=True, controls=[
                T.text(name, 16 if mobile else 18, T.W.W_700),
                T.text(f"{number} · {role}", 14, T.W.W_600, T.PINK),
                T.muted(duty, 12 if mobile else 13),
                ft.Container(content=T.muted(email, 11 if mobile else 13), url=f"mailto:{email}")])]))


def build(app):
    m = app.mobile
    preview = ft.Column(spacing=10, controls=[
        T.text("LineLift is an innovative, web-based transaction reservation and queue tracking system developed "
               "by the students of 3rd-year from Bachelor of Science in Computer Science class of College of "
               "Computer Studies (CCS) at Camarines Sur Polytechnic Colleges (CSPC). The platform was created with "
               "the aim of modernizing the administrative services at the campus, eliminating the need for long, "
               "unpredictable lines of people and the waiting from early morning for administrative services."),
        T.text("The problem that it solves", 18, T.W.W_700, T.PINK),
        T.text("In the past, CSPC students have had to come to the campus guard station as early as 5:00 AM to be "
               "able to get in line, and often find themselves disappointed that the line was full, or had reached "
               "its daily limit, before they arrived. LineLift puts an end to this uncertainty by bringing the "
               "queuing process online."),
        T.text("The Development Team", 18, T.W.W_700, T.PINK),
        T.text("LineLift is proudly created by 3rd-year Computer Science students of Camarines Sur Polytechnic "
               "Colleges:"),
        *[member(*t, m) for t in TEAM]])
    return [
        ft.Container(height=14),
        ft.Row([T.lockup(78 if m else 116)], alignment=ft.MainAxisAlignment.CENTER),
        ft.Container(height=10),
        ft.Row([T.gradient_button("Get Started", lambda e: app.start())], alignment=ft.MainAxisAlignment.CENTER),
        ft.Container(height=36 if m else 52),
        ft.Row([T.text("P R E V I E W", 15, T.W.W_600, T.SOFT)], alignment=ft.MainAxisAlignment.CENTER),
        ft.Container(content=preview, padding=18 if m else 26, border_radius=14,
                     border=ft.Border.all(1, T.a(T.WHITE, 0.22)), bgcolor=T.a(T.WHITE, 0.08)),
    ]
