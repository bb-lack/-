import flet as ft
from uiMobile import MobileUI


def main(page: ft.Page):
    app = MobileUI(page)


if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 8000))
    ft.run(target=main, port=port, view=ft.AppView.WEB_BROWSER)