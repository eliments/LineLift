"""Colors and small building blocks so every screen looks the same."""
import flet as ft

GOLD, PINK, BLUE, NAVY, INK, DEEP = "#F2B01E", "#F2BAE8", "#0C7BB3", "#17306B", "#15203B", "#06143D"
WHITE, SOFT, BAD, OK = "#FFFFFF", "#C9D6F2", "#FFB4AB", "#1D7A4A"
OPEN_BG, OPEN_FG, SHUT_BG, SHUT_FG = "#E3F3EA", "#14532D", "#FDE8E6", "#B3261E"
W = ft.FontWeight


def a(color, opacity):
    """A color with transparency."""
    return ft.Colors.with_opacity(opacity, color)


# ---- text ------------------------------------------------------------------
def text(value, size=15, weight=None, color=WHITE, **kw):
    return ft.Text(value, size=size, weight=weight, color=color, **kw)


def h2(value):
    return text(value, 22, W.W_700)


def h3(value, color=WHITE):
    return text(value, 18, W.W_700, color)


def muted(value, size=14, color=SOFT, **kw):
    return text(value, size, None, color, **kw)


# ---- buttons ---------------------------------------------------------------
def _style(side=None, color=None):
    return ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=8), side=side, color=color,
                          padding=ft.Padding.symmetric(horizontal=18, vertical=14))


def primary(label, on_click, disabled=False, expand=False):
    return ft.Button(content=label, bgcolor=GOLD, color=DEEP, on_click=on_click, disabled=disabled,
                     style=_style(), expand=expand, opacity=0.4 if disabled else 1)


def navy(label, on_click, disabled=False, expand=False):
    return ft.Button(content=label, bgcolor=NAVY, color=WHITE, on_click=on_click, disabled=disabled,
                     style=_style(), expand=expand, opacity=0.4 if disabled else 1)


def ghost(label, on_click, color=WHITE, disabled=False, expand=False):
    return ft.OutlinedButton(content=label, on_click=on_click, disabled=disabled, expand=expand,
                             style=_style(ft.BorderSide(1, a(color, 0.65)), color), opacity=0.4 if disabled else 1)


def danger(label, on_click, disabled=False, color=BAD):
    return ghost(label, on_click, color, disabled)


def gradient_button(label, on_click):
    return ft.Container(
        content=text(label, 18, W.W_800, DEEP, text_align=ft.TextAlign.CENTER), on_click=on_click, ink=True,
        padding=ft.Padding.symmetric(horizontal=48, vertical=14), border_radius=999, alignment=ft.Alignment.CENTER,
        gradient=ft.LinearGradient(begin=ft.Alignment.CENTER_LEFT, end=ft.Alignment.CENTER_RIGHT, colors=[BLUE, PINK]),
        shadow=ft.BoxShadow(blur_radius=26, color=a(BLUE, 0.45), offset=ft.Offset(0, 8)))


# ---- boxes -----------------------------------------------------------------
def outlined(content, padding=16, **kw):
    """Transparent box with a light outline: the gradient shows through."""
    return ft.Container(content=content, padding=padding, border=ft.Border.all(1.5, a(WHITE, 0.55)),
                        border_radius=14, bgcolor=a("#010A32", 0.38), **kw)


def gradient_card(content, padding=20, **kw):
    return ft.Container(
        content=content, padding=padding, border_radius=14,
        gradient=ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=[BLUE, PINK]),
        shadow=ft.BoxShadow(blur_radius=30, color=a("#000000", 0.35), offset=ft.Offset(0, 10)), **kw)


def alert(message):
    return ft.Container(content=text(message, 15, W.W_600, DEEP), bgcolor=GOLD, padding=12, border_radius=10)


def chip(label, bg=GOLD, fg=DEEP):
    return ft.Container(content=text(label, 12, W.W_700, fg), bgcolor=bg, border_radius=99,
                        padding=ft.Padding.symmetric(horizontal=10, vertical=3))


def field(hint=None, **kw):
    """A text box. Its name goes above it (see labeled), so nothing overlaps the border."""
    return ft.TextField(
        hint_text=hint,
        hint_style=ft.TextStyle(color=a(INK, 0.5), size=15),
        filled=True,
        bgcolor="#EEF1F7",
        color=INK,
        text_size=16,
        content_padding=ft.Padding.symmetric(horizontal=14, vertical=14),
        border=ft.InputBorder.OUTLINE,
        border_color=a(INK, 0.3),
        border_radius=8,
        **kw
    )


def labeled(label, control, color=WHITE, note=None):
    """A clear label above a field, with an optional short explanation under it."""
    parts = [text(label, 15, W.W_700, color)]
    if note:
        parts.append(text(note, 13, None, color if color != WHITE else SOFT))
    parts.append(control)
    return ft.Column(parts, spacing=4, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)


def actions(mobile, *controls):
    """Buttons side by side on a wide screen, stacked full-width on a phone."""
    if mobile:
        return ft.Column(list(controls), spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    return ft.Row(list(controls), spacing=10)


STRETCH = ft.CrossAxisAlignment.STRETCH


def dropdown(options, value=None, hint=None, **kw):
    return ft.Dropdown(hint_text=hint, hint_style=ft.TextStyle(color=a(INK, 0.5), size=15), value=value, filled=True,
                       bgcolor="#EEF1F7", color=INK, text_size=16, border_radius=8, border_color=a(INK, 0.3),
                       content_padding=ft.Padding.symmetric(horizontal=14, vertical=10),
                       options=[ft.DropdownOption(key=k, text=t) for k, t in options], **kw)


def bar(fraction, color=OK):
    """A thin progress bar made from two flexible pieces."""
    part = max(0, min(1000, int(fraction * 1000)))
    pieces = [ft.Container(expand=part, bgcolor=color)] if part else []
    if part < 1000:
        pieces.append(ft.Container(expand=1000 - part))
    return ft.Container(content=ft.Row(pieces, spacing=0), height=8, border_radius=4, bgcolor=a(WHITE, 0.22),
                        clip_behavior=ft.ClipBehavior.ANTI_ALIAS)


# ---- the LineLift logo (mark + gradient wordmark) ----------------------------
def wordmark(height):
    gradient = ft.LinearGradient(begin=ft.Alignment.TOP_LEFT, end=ft.Alignment.BOTTOM_RIGHT, colors=[BLUE, PINK])
    return ft.ShaderMask(
        shader=gradient, blend_mode=ft.BlendMode.SRC_IN,
        content=ft.Column(spacing=0, tight=True, controls=[
            ft.Text("LINE", style=ft.TextStyle(size=height * 0.5, weight=W.W_800, letter_spacing=2, color=WHITE)),
            ft.Text("LIFT", style=ft.TextStyle(size=height * 0.4, weight=W.W_300, letter_spacing=9, color=WHITE))]))


def mark(height):
    return ft.Image(src="linelift-mark.png", height=height, width=height * 104 / 136, fit=ft.BoxFit.CONTAIN)


def lockup(height):
    return ft.Row([mark(height), wordmark(height)], alignment=ft.MainAxisAlignment.CENTER,
                  vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=height * 0.14, tight=True)
