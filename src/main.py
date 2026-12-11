import flet as ft


def main(page: ft.Page):
    page.title = "LineLift"
    page.add(ft.Text("Hello, LineLift"))


if __name__ == "__main__":
    ft.run(main)