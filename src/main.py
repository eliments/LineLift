"""Flet entry point for the packaged LineLift application."""
import os

import flet as ft

from linelift import config
from linelift.main import main


def run() -> None:
    assets = os.path.join(os.path.dirname(os.path.abspath(__file__)), "linelift", "assets")
    if config.VIEW == "web":
        ft.run(main, assets_dir=assets, view=ft.AppView.WEB_BROWSER, port=config.PORT)
    else:
        ft.run(main, assets_dir=assets)


if __name__ == "__main__":
    run()
