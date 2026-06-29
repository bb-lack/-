import flet as ft
from core import COLORS, format_gb, format_minutes, format_price


class CardHandler:
    def __init__(self, page):
        self.page = page

    def create_tariff_card(self, tariff, is_selected, on_select, on_edit, on_delete):
        # Используем ft.Border.all() вместо ft.border.all()
        border = ft.Border.all(2, COLORS["accent_green"]) if is_selected else None

        return ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Text(tariff.get('name', ''), size=16, weight=ft.FontWeight.BOLD,
                                            color=COLORS["white"]),
                                    ft.Text(f"#{tariff.get('id', '')}", size=11, color=COLORS["gray"]),
                                    ft.Row(
                                        [
                                            ft.Text(f"📱 {tariff.get('operator', '')}", size=13, color=COLORS["white"]),
                                            ft.Text(f"📋 {tariff.get('service_type', '')}", size=13,
                                                    color=COLORS["white"]),
                                        ],
                                        spacing=10,
                                    ),
                                    ft.Row(
                                        [
                                            ft.Text(f"📶 {format_gb(tariff.get('gb', 0))}", size=12,
                                                    color=COLORS["gray"],
                                                    expand=True),
                                            ft.Text(f"⏱ {format_minutes(tariff.get('minutes', 0))}", size=12,
                                                    color=COLORS["gray"], expand=True),
                                            ft.Text(
                                                f"💰 {format_price(tariff.get('price', 0), tariff.get('period', 'В месяц'))}",
                                                size=12, color=COLORS["gray"], expand=True),
                                        ],
                                    ),
                                ],
                                expand=True,
                                spacing=3,
                            ),
                            ft.Column(
                                [
                                    self._action_button("✏️", lambda e: on_edit(tariff), COLORS["blue"]),
                                    self._action_button("🗑️", lambda e: on_delete(tariff), COLORS["delete_btn"]),
                                ],
                                spacing=5,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                width=50,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ],
                spacing=5,
            ),
            padding=ft.Padding(left=12, right=12, top=10, bottom=10),
            bgcolor=COLORS["bg_card"],
            border_radius=10,
            border=border,  # Используем исправленную переменную
            on_click=lambda e: on_select(tariff),
        )

    def create_sale_card(self, sale, is_selected, on_select, on_edit, on_status, on_delete):
        status_color = COLORS["accent_green"] if sale.get('status') == "Оплачено" else COLORS["danger_red"]
        # Используем ft.Border.all() вместо ft.border.all()
        border = ft.Border.all(2, COLORS["accent_green"]) if is_selected else None

        return ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Column(
                                [
                                    ft.Row(
                                        [
                                            ft.Text(sale.get('tariff_name', ''), size=15, weight=ft.FontWeight.BOLD,
                                                    color=COLORS["white"], expand=True),
                                            ft.Text(sale.get('status', ''), size=12, weight=ft.FontWeight.BOLD,
                                                    color=status_color),
                                        ],
                                        alignment=ft.MainAxisAlignment.START,
                                    ),
                                    ft.Row(
                                        [
                                            ft.Text(f"ЧЕК: {sale.get('id', '')}", size=10, color=COLORS["gray"],
                                                    expand=True),
                                            ft.Text(f"📅 {sale.get('sale_date', '')}", size=10, color=COLORS["gray"]),
                                        ],
                                    ),
                                    ft.Row(
                                        [
                                            ft.Text(f"👤 {sale.get('manager', '')}", size=12, color=COLORS["white"]),
                                            ft.Text(f"💳 {sale.get('pay_type', '')}", size=12, color=COLORS["white"]),
                                        ],
                                        spacing=10,
                                    ),
                                    ft.Row(
                                        [
                                            ft.Text(f"📶 {sale.get('gb', 0)} ГБ", size=10, color=COLORS["gray"],
                                                    expand=True),
                                            ft.Text(f"⏱ {sale.get('minutes', 0)} мин", size=10, color=COLORS["gray"],
                                                    expand=True),
                                            ft.Text(f"💰 {sale.get('price', 0)} ₽", size=10, color=COLORS["gray"],
                                                    expand=True),
                                            ft.Text(f"📦 {sale.get('quantity', 0)} шт", size=10, color=COLORS["gray"],
                                                    expand=True),
                                        ],
                                    ),
                                    ft.Text(f"ИТОГО: {sale.get('total_price', 0)} ₽", size=16,
                                            weight=ft.FontWeight.BOLD,
                                            color=COLORS["accent_green"]),
                                ],
                                expand=True,
                                spacing=3,
                            ),
                            ft.Column(
                                [
                                    self._action_button("✏️", lambda e: on_edit(sale), COLORS["blue"]),
                                    self._action_button("🔄", lambda e: on_status(sale), COLORS["status_btn"]),
                                    self._action_button("🗑️", lambda e: on_delete(sale), COLORS["delete_btn"]),
                                ],
                                spacing=5,
                                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                width=50,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                ],
                spacing=5,
            ),
            padding=ft.Padding(left=12, right=12, top=10, bottom=10),
            bgcolor=COLORS["bg_card"],
            border_radius=10,
            border=border,  # Используем исправленную переменную
            on_click=lambda e: on_select(sale),
        )

    def _action_button(self, text, on_click, color):
        return ft.Container(
            content=ft.Text(text, size=18),
            on_click=on_click,
            padding=ft.Padding(left=8, right=8, top=6, bottom=6),
            bgcolor=color,
            border_radius=8,
            width=40,
            height=40,
            alignment=ft.Alignment.CENTER,
        )