"""Loading screen: the mark slides in from the left, LINE LIFT from the right."""
import flet as ft

from .. import theme as T


def build(app):
    h = 84 if app.mobile else 130
    slide = ft.Animation(900, ft.AnimationCurve.EASE_OUT)
    mark = ft.Container(content=T.mark(h), offset=ft.Offset(-12, 0), animate_offset=slide)
    word = ft.Container(content=T.wordmark(h), offset=ft.Offset(12, 0), animate_offset=slide)
    view = ft.Container(
        expand=True, alignment=ft.Alignment.CENTER, clip_behavior=ft.ClipBehavior.HARD_EDGE, bgcolor="#0B2A5A",
        image=ft.DecorationImage(src="splash-bg.jpg", fit=ft.BoxFit.COVER),
        content=ft.Row([mark, word], alignment=ft.MainAxisAlignment.CENTER,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=h * 0.14, tight=True))
    return view, mark, word
