import flet as ft
from uiMobile import MobileUI


def main(page: ft.Page):
    app = MobileUI(page)


if __name__ == "__main__":
    ft.app(target=main)