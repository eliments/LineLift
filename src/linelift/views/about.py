from __future__ import annotations

import os

import flet as ft

from .. import theme as T
from ..app_info import APP_VERSION
from ..security import HMACAuditLog


def build(app) -> list[ft.Control]:
    """Responsive About view styled for LineLift's glassmorphism shell."""
    status_text = T.text(
        "Audit status: Not yet checked",
        13,
        color=T.a(T.WHITE, 0.8),
    )

    def on_verify_click(_: ft.ControlEvent) -> None:
        secret = os.getenv("LINELIFT_AUDIT_SECRET", "dev-default-secret")
        audit = HMACAuditLog(secret_key=secret)
        valid, message = audit.verify_chain()
        status_text.value = f"Audit status: {message}"
        status_text.color = "#81C784" if valid else "#E57373"
        app.page.update()

    card = ft.Container(
        padding=22,
        border_radius=16,
        bgcolor=T.a(T.WHITE, 0.08),
        border=ft.Border.all(1, T.a(T.WHITE, 0.22)),
        content=ft.Column(
            spacing=12,
            controls=[
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        T.text("About LineLift", 22, T.W.W_800),
                        T.ghost("Back", lambda _: app.back()),
                    ],
                ),
                T.text(f"Version {APP_VERSION}", 14, T.W.W_600, color="#90CAF9"),
                T.text(
                    "Smart campus queue management and appointment scheduling with "
                    "HMAC-SHA256 tamper-evident security auditing and Nager.Date holiday awareness.",
                    14,
                    color=T.a(T.WHITE, 0.88),
                ),
                ft.Divider(color=T.a(T.WHITE, 0.16)),
                T.text("Development Team", 16, T.W.W_700),
                T.text(
                    "• Carla Eloisa Relorcasa\n"
                    "• Joseph Ryan Peñaflor\n"
                    "• Dean Victor Flores",
                    14,
                    color=T.a(T.WHITE, 0.85),
                ),
                ft.Divider(color=T.a(T.WHITE, 0.16)),
                T.text("Security & Audit Integrity", 16, T.W.W_700),
                ft.Row(
                    wrap=True,
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Button(
                            "Verify Audit Chain",
                            icon=ft.Icons.VERIFIED_USER,
                            on_click=on_verify_click,
                        ),
                        status_text,
                    ],
                ),
                ft.Divider(color=T.a(T.WHITE, 0.16)),
                T.text("License: MIT License • © 2026 LineLift", 13, color=T.a(T.WHITE, 0.7)),
            ],
        ),
    )

    return [
        ft.ResponsiveRow(
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.Container(
                    col={"xs": 12, "sm": 11, "md": 9, "lg": 7},
                    content=card,
                )
            ],
        )
    ]


def build_about_view(page: ft.Page | None = None) -> ft.Container:
    """Standalone wrapper kept for compatibility."""
    class _DummyApp:
        def __init__(self, p: ft.Page | None) -> None:
            self.page = p

        def back(self) -> None:
            pass

    return ft.Container(expand=True, content=ft.Column(build(_DummyApp(page))))
