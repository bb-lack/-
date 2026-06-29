import flet as ft
from db import db
from core import (
    COLORS,
    apply_filters,
    init_test_data,
    MANAGERS,
    OPERATORS,
    SERVICES,
    PERIODS,
    STATUSES,
    PAY_TYPES,
    get_tariff_by_name
)
from cardLog import CardHandler
from datetime import datetime
import os
import subprocess
import sys
from functools import partial


class MobileUI:
    def __init__(self, page: ft.Page):
        self.page = page
        self.page.title = "Учет продаж тарифов"
        self.page.theme_mode = ft.ThemeMode.DARK
        self.page.bgcolor = COLORS["bg"]
        self.page.padding = 0

        self.current_mode = "tariffs"
        self.filters = {}
        self.selected_item_id = None
        self.cards_data = []

        self.current_manager = MANAGERS[0]
        self.report_dropdown = None
        self.format_dropdown = None
        self.manager_dropdown = None
        self.current_dialog = None
        self._pending_report = None
        self.sale_manager_label = None
        self.report_filename_field = None

        self.current_screen = "main"
        self.current_item = None
        self.current_action = None
        self.temp_data = {}

        self.card_handler = CardHandler(page)

        self._check_and_install_dependencies()

        init_test_data(db)
        self.build()

    def _check_and_install_dependencies(self):
        """Проверяет и устанавливает зависимости для отчетов"""
        missing = []

        try:
            import openpyxl
        except ImportError:
            missing.append("openpyxl")

        try:
            import docx
        except ImportError:
            missing.append("python-docx")

        if missing:
            self._show_snack(f"Устанавливаю зависимости: {', '.join(missing)}...")
            for pkg in missing:
                try:
                    subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])
                except:
                    pass

    def build(self):
        self.main_container = ft.Container(expand=True)

        self.page.add(
            self._build_header(),
            self._build_search_row(),
            self.main_container,
            self._build_bottom_tabs(),
        )
        self.load_data()

    def _build_header(self):
        return ft.Container(
            content=ft.Row(
                [
                    ft.Text("📄", size=28),
                    ft.Text("Учет продаж", size=18, weight=ft.FontWeight.BOLD, color=COLORS["white"], expand=True),
                    ft.Container(
                        content=ft.Text("➕", size=24),
                        bgcolor=COLORS["add_btn"],
                        border_radius=8,
                        padding=ft.Padding(left=10, right=10, top=5, bottom=5),
                        on_click=self._show_add_screen,
                    ),
                ],
                alignment=ft.MainAxisAlignment.START,
            ),
            padding=ft.Padding(left=10, right=10, top=8, bottom=8),
            bgcolor=COLORS["header_bg"],
        )

    def _build_search_row(self):
        self.search_field = ft.TextField(
            hint_text="🔍 Поиск...",
            hint_style=ft.TextStyle(color=COLORS["gray"]),
            bgcolor=COLORS["bg_input"],
            color=COLORS["white"],
            border_radius=10,
            expand=True,
            height=40,
            on_change=self.on_search,
            border_color=COLORS["bg_input"],
        )

        return ft.Container(
            content=ft.Row(
                [
                    self.search_field,
                    ft.Container(
                        content=ft.Text("⚙️", size=20),
                        bgcolor=COLORS["bg_input"],
                        border_radius=10,
                        padding=ft.Padding(left=10, right=10, top=5, bottom=5),
                        on_click=self.show_filters,
                        height=40,
                    ),
                ],
                spacing=8,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            padding=ft.Padding(left=10, right=10, top=8, bottom=5),
        )

    def _build_bottom_tabs(self):
        self.tariff_tab = self._create_tab("📋", "Тарифы", lambda e: self.switch_mode("tariffs"), True)
        self.sale_tab = self._create_tab("💰", "Продажи", lambda e: self.switch_mode("sales"), False)
        self.settings_tab = self._create_tab("⚙️", "Настройки", lambda e: self.show_settings(), False)

        return ft.Container(
            content=ft.Row([self.tariff_tab, self.sale_tab, self.settings_tab], spacing=0),
            bgcolor=COLORS["header_bg"],
            height=60,
        )

    def _create_tab(self, icon, label, on_click, active):
        return ft.Container(
            content=ft.Column(
                [
                    ft.Text(icon, size=24),
                    ft.Text(label, size=11, color=COLORS["white"] if active else COLORS["gray"]),
                ],
                spacing=2,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding(left=5, right=5, top=5, bottom=5),
            on_click=on_click,
            expand=True,
            bgcolor=COLORS["button_active"] if active else COLORS["button_inactive"],
        )

    def switch_mode(self, mode):
        self.current_mode = mode
        self.selected_item_id = None
        self.current_screen = "main"
        self.tariff_tab.bgcolor = COLORS["button_active"] if mode == "tariffs" else COLORS["button_inactive"]
        self.tariff_tab.content.controls[1].color = COLORS["white"] if mode == "tariffs" else COLORS["gray"]
        self.sale_tab.bgcolor = COLORS["button_active"] if mode == "sales" else COLORS["button_inactive"]
        self.sale_tab.content.controls[1].color = COLORS["white"] if mode == "sales" else COLORS["gray"]
        self.settings_tab.bgcolor = COLORS["button_inactive"]
        self.settings_tab.content.controls[1].color = COLORS["gray"]
        self.load_data()

    def on_search(self, e):
        if self.search_field.value:
            self.filters['search'] = self.search_field.value
        else:
            self.filters.pop('search', None)
        self.load_data()

    def load_data(self):
        if self.current_screen != "main":
            return

        self.cards_container = ft.Column(spacing=10, scroll=ft.ScrollMode.AUTO, expand=True)
        self.cards_data = []

        data = db.get_sales() if self.current_mode == "sales" else db.get_tariffs()
        filtered = apply_filters(data, self.filters, self.current_mode)
        self.cards_data = filtered

        for item in filtered:
            is_selected = (self.selected_item_id == item.get('id'))
            if self.current_mode == "tariffs":
                card = self.card_handler.create_tariff_card(
                    item,
                    is_selected,
                    self.select_item,
                    lambda e, i=item: self.show_edit_screen("tariff", i),
                    lambda e, i=item: self.show_delete_screen("tariff", i)
                )
            else:
                card = self.card_handler.create_sale_card(
                    item,
                    is_selected,
                    self.select_item,
                    lambda e, i=item: self.show_edit_screen("sale", i),
                    lambda e, i=item: self.show_status_screen("sale", i),
                    lambda e, i=item: self.show_delete_screen("sale", i)
                )
            self.cards_container.controls.append(card)

        self.main_container.content = self.cards_container
        self.page.update()

    def select_item(self, item):
        self.selected_item_id = None if self.selected_item_id == item.get('id') else item.get('id')
        self.load_data()

    def show_edit_screen(self, item_type, item, e=None):
        self.current_screen = "edit"
        self.current_item = item
        self.current_action = "edit"
        self.temp_data = item.copy()

        if item_type == "tariff":
            self._show_edit_tariff_form(item)
        else:
            self._show_edit_sale_form(item)

    def _show_edit_tariff_form(self, tariff):
        self.name_field = ft.TextField(label="Название", value=tariff.get('name', ''))
        self.op_drop = ft.Dropdown(
            label="Оператор",
            options=[ft.dropdown.Option(op) for op in OPERATORS],
            value=tariff.get('operator', OPERATORS[0]),
        )
        self.srv_drop = ft.Dropdown(
            label="Услуга",
            options=[ft.dropdown.Option(srv) for srv in SERVICES],
            value=tariff.get('service_type', SERVICES[0]),
        )
        self.gb_field = ft.TextField(
            label="Гигабайты",
            value=str(tariff.get('gb', 0)) if tariff.get('gb') != -1 else "",
            hint_text="-1 = безлимит",
        )
        self.min_field = ft.TextField(
            label="Минуты",
            value=str(tariff.get('minutes', 0)) if tariff.get('minutes') != -1 else "",
            hint_text="-1 = безлимит",
        )
        self.price_field = ft.TextField(
            label="Цена",
            value=str(tariff.get('price', 0)),
        )
        self.period_drop = ft.Dropdown(
            label="Период",
            options=[ft.dropdown.Option(p) for p in PERIODS],
            value=tariff.get('period', PERIODS[0]),
        )

        form_content = ft.Column(
            [
                ft.Text(f"✏️ Редактирование тарифа #{tariff.get('id', '')}",
                        size=20, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                ft.Divider(),
                self.name_field,
                self.op_drop,
                self.srv_drop,
                self.gb_field,
                self.min_field,
                self.price_field,
                self.period_drop,
            ],
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

        self.main_container.content = ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=form_content,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.FilledButton(
                                    "Отмена",
                                    bgcolor=COLORS["danger_red"],
                                    color=COLORS["white"],
                                    on_click=lambda e: self._cancel_edit()
                                ),
                                ft.FilledButton(
                                    "Сохранить",
                                    bgcolor=COLORS["accent_green"],
                                    on_click=lambda e: self._save_edited_tariff(tariff)
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=10,
                        ),
                        padding=ft.Padding(top=10, bottom=0),
                    ),
                ],
                spacing=0,
                expand=True,
            ),
            padding=20,
            expand=True,
        )
        self.page.update()

    def _save_edited_tariff(self, tariff):
        try:
            gb = int(self.gb_field.value) if self.gb_field.value and self.gb_field.value != '-1' else -1
            minutes = int(self.min_field.value) if self.min_field.value and self.min_field.value != '-1' else -1
            price = int(self.price_field.value) if self.price_field.value else 0

            db.update_tariff(
                tariff.get('id'),
                self.name_field.value,
                self.op_drop.value,
                self.srv_drop.value,
                gb,
                minutes,
                price,
                self.period_drop.value
            )
            self._back_to_main()
            self._show_snack(f"Тариф {self.name_field.value} обновлен")
        except Exception as e:
            self._show_snack(f"Ошибка: {str(e)}")

    def _show_edit_sale_form(self, sale):
        tariff_names = [t.get('name') for t in db.get_tariffs()]

        self.tariff_drop = ft.Dropdown(
            label="Тариф",
            options=[ft.dropdown.Option(name) for name in tariff_names],
            value=sale.get('tariff_name'),
        )
        self.mgr_drop = ft.Dropdown(
            label="Менеджер",
            options=[ft.dropdown.Option(m) for m in MANAGERS],
            value=sale.get('manager') if sale.get('manager') else self.current_manager,
        )
        self.qty_field = ft.TextField(
            label="Количество",
            value=str(sale.get('quantity', 1)),
        )
        self.date_field = ft.TextField(
            label="Дата",
            value=sale.get('sale_date', datetime.now().strftime("%Y-%m-%d")),
        )
        self.pay_drop = ft.Dropdown(
            label="Тип оплаты",
            options=[ft.dropdown.Option(p) for p in PAY_TYPES],
            value=sale.get('pay_type'),
        )
        self.status_drop = ft.Dropdown(
            label="Статус",
            options=[ft.dropdown.Option(s) for s in STATUSES],
            value=sale.get('status'),
        )

        form_content = ft.Column(
            [
                ft.Text(f"✏️ Редактирование продажи {sale.get('id', '')}",
                        size=20, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                ft.Divider(),
                self.tariff_drop,
                self.mgr_drop,
                self.qty_field,
                self.date_field,
                self.pay_drop,
                self.status_drop,
            ],
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

        self.main_container.content = ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=form_content,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.FilledButton(
                                    "Отмена",
                                    bgcolor=COLORS["danger_red"],
                                    color=COLORS["white"],
                                    on_click=lambda e: self._cancel_edit()
                                ),
                                ft.FilledButton(
                                    "Сохранить",
                                    bgcolor=COLORS["accent_green"],
                                    on_click=lambda e: self._save_edited_sale(sale)
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=10,
                        ),
                        padding=ft.Padding(top=10, bottom=0),
                    ),
                ],
                spacing=0,
                expand=True,
            ),
            padding=20,
            expand=True,
        )
        self.page.update()

    def _save_edited_sale(self, sale):
        try:
            tariff_name = self.tariff_drop.value
            tariff = get_tariff_by_name(db, tariff_name)
            quantity = int(self.qty_field.value) if self.qty_field.value else 1

            if tariff:
                total_price = tariff.get('price', 0) * quantity
                db.update_sale(
                    sale.get('id'),
                    tariff_name,
                    tariff.get('operator', ''),
                    tariff.get('service_type', ''),
                    tariff.get('gb', 0),
                    tariff.get('minutes', 0),
                    tariff.get('price', 0),
                    quantity,
                    total_price,
                    self.mgr_drop.value,
                    self.date_field.value,
                    self.pay_drop.value,
                    self.status_drop.value
                )
                self._back_to_main()
                self._show_snack(f"Продажа {sale.get('id')} обновлена")
        except Exception as e:
            self._show_snack(f"Ошибка: {str(e)}")

    def _cancel_edit(self):
        self._back_to_main()
        self._show_snack("Редактирование отменено")

    def show_delete_screen(self, item_type, item, e=None):
        self.current_screen = "delete"
        self.current_item = item
        self.current_action = "delete"
        self.temp_data = item.copy()

        if item_type == "tariff":
            title = f"🗑️ Удаление тарифа"
            content = f"ID: {item.get('id', '')}\nНазвание: {item.get('name', '')}\nОператор: {item.get('operator', '')}"
            on_confirm = lambda e: self._confirm_delete_tariff(item)
        else:
            title = f"🗑️ Удаление продажи"
            content = f"ID: {item.get('id', '')}\nТариф: {item.get('tariff_name', '')}\nСумма: {item.get('total_price', 0)} ₽"
            on_confirm = lambda e: self._confirm_delete_sale(item)

        self.main_container.content = ft.Container(
            content=ft.Column(
                [
                    ft.Text(title, size=20, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                    ft.Divider(),
                    ft.Text(content, size=16, color=COLORS["white"]),
                    ft.Container(expand=True),
                    ft.Row(
                        [
                            ft.FilledButton(
                                "Отмена",
                                bgcolor=COLORS["gray"],
                                on_click=lambda e: self._cancel_delete()
                            ),
                            ft.FilledButton(
                                "Удалить",
                                bgcolor=COLORS["delete_btn"],
                                color=COLORS["white"],
                                on_click=on_confirm
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=10,
                    ),
                ],
                spacing=20,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            ),
            padding=20,
            expand=True,
        )
        self.page.update()

    def _cancel_delete(self):
        self._back_to_main()
        self._show_snack("Удаление отменено")

    def _confirm_delete_tariff(self, tariff):
        db.delete_tariff(tariff.get('id'))
        self._back_to_main()
        self._show_snack(f"Тариф {tariff.get('name')} удален")

    def _confirm_delete_sale(self, sale):
        db.delete_sale(sale.get('id'))
        self._back_to_main()
        self._show_snack(f"Продажа {sale.get('id')} удалена")

    def show_status_screen(self, item_type, item, e=None):
        self.current_screen = "status"
        self.current_item = item
        self.current_action = "status"
        self.temp_data = item.copy()

        new_status = "Неоплачено" if item.get('status') == "Оплачено" else "Оплачено"

        self.main_container.content = ft.Container(
            content=ft.Column(
                [
                    ft.Text("🔄 Изменение статуса", size=20, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                    ft.Divider(),
                    ft.Text(
                        f"ID: {item.get('id', '')}\n"
                        f"Тариф: {item.get('tariff_name', '')}\n"
                        f"Текущий статус: {item.get('status', '')}\n"
                        f"Новый статус: {new_status}",
                        size=16,
                        color=COLORS["white"],
                    ),
                    ft.Container(expand=True),
                    ft.Row(
                        [
                            ft.FilledButton(
                                "Отмена",
                                bgcolor=COLORS["gray"],
                                on_click=lambda e: self._cancel_status()
                            ),
                            ft.FilledButton(
                                "Изменить",
                                bgcolor=COLORS["status_btn"],
                                color=COLORS["white"],
                                on_click=lambda e: self._confirm_status_change(item, new_status)
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                        spacing=10,
                    ),
                ],
                spacing=20,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                expand=True,
            ),
            padding=20,
            expand=True,
        )
        self.page.update()

    def _cancel_status(self):
        self._back_to_main()
        self._show_snack("Изменение статуса отменено")

    def _confirm_status_change(self, sale, new_status):
        db.update_sale_status(sale.get('id'), new_status)
        self._back_to_main()
        self._show_snack(f"Статус продажи {sale.get('id')} изменен на {new_status}")

    def _show_add_screen(self, e):
        self.current_screen = "add"
        self.current_item = None
        self.current_action = "add"
        self.temp_data = {}

        if self.current_mode == "tariffs":
            self._show_add_tariff_form()
        else:
            self._show_add_sale_form()

    def _show_add_tariff_form(self):
        self.name_field = ft.TextField(label="Название")
        self.op_drop = ft.Dropdown(
            label="Оператор",
            options=[ft.dropdown.Option(op) for op in OPERATORS],
            value=OPERATORS[0],
        )
        self.srv_drop = ft.Dropdown(
            label="Услуга",
            options=[ft.dropdown.Option(srv) for srv in SERVICES],
            value=SERVICES[0],
        )
        self.gb_field = ft.TextField(
            label="Гигабайты",
            hint_text="-1 = безлимит",
        )
        self.min_field = ft.TextField(
            label="Минуты",
            hint_text="-1 = безлимит",
        )
        self.price_field = ft.TextField(
            label="Цена",
        )
        self.period_drop = ft.Dropdown(
            label="Период",
            options=[ft.dropdown.Option(p) for p in PERIODS],
            value=PERIODS[0],
        )

        form_content = ft.Column(
            [
                ft.Text("➕ Добавление тарифа",
                        size=20, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                ft.Divider(),
                self.name_field,
                self.op_drop,
                self.srv_drop,
                self.gb_field,
                self.min_field,
                self.price_field,
                self.period_drop,
            ],
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

        self.main_container.content = ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=form_content,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.FilledButton(
                                    "Отмена",
                                    bgcolor=COLORS["danger_red"],
                                    color=COLORS["white"],
                                    on_click=lambda e: self._cancel_add()
                                ),
                                ft.FilledButton(
                                    "Добавить",
                                    bgcolor=COLORS["add_btn"],
                                    on_click=lambda e: self._add_tariff()
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=10,
                        ),
                        padding=ft.Padding(top=10, bottom=0),
                    ),
                ],
                spacing=0,
                expand=True,
            ),
            padding=20,
            expand=True,
        )
        self.page.update()

    def _add_tariff(self):
        try:
            gb = int(self.gb_field.value) if self.gb_field.value and self.gb_field.value != '-1' else -1
            minutes = int(self.min_field.value) if self.min_field.value and self.min_field.value != '-1' else -1
            price = int(self.price_field.value) if self.price_field.value else 0

            db.add_tariff(
                self.name_field.value,
                self.op_drop.value,
                self.srv_drop.value,
                gb,
                minutes,
                price,
                self.period_drop.value
            )
            self._back_to_main()
            self._show_snack(f"Тариф {self.name_field.value} добавлен")
        except Exception as e:
            self._show_snack(f"Ошибка: {str(e)}")

    def _show_add_sale_form(self):
        tariff_names = [t.get('name') for t in db.get_tariffs()]

        self.tariff_drop = ft.Dropdown(
            label="Тариф",
            options=[ft.dropdown.Option(name) for name in tariff_names],
            value=tariff_names[0] if tariff_names else None,
        )
        self.qty_field = ft.TextField(
            label="Количество",
            value="1",
        )
        self.date_field = ft.TextField(
            label="Дата",
            value=datetime.now().strftime("%Y-%m-%d"),
        )
        self.pay_drop = ft.Dropdown(
            label="Тип оплаты",
            options=[ft.dropdown.Option(p) for p in PAY_TYPES],
            value=PAY_TYPES[0],
        )
        self.status_drop = ft.Dropdown(
            label="Статус",
            options=[ft.dropdown.Option(s) for s in STATUSES],
            value=STATUSES[0],
        )

        self.sale_manager_label = ft.Text(f"👤 Продавец: {self.current_manager}", size=14, color=COLORS["gray"])

        form_content = ft.Column(
            [
                ft.Text("➕ Добавление продажи",
                        size=20, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                ft.Divider(),
                self.sale_manager_label,
                ft.Row(
                    [
                        ft.TextButton(
                            "🔄 Обновить продавца",
                            on_click=self._refresh_manager_label
                        ),
                    ],
                    spacing=5,
                ),
                ft.Divider(height=5),
                self.tariff_drop,
                self.qty_field,
                self.date_field,
                self.pay_drop,
                self.status_drop,
            ],
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
            expand=True,
        )

        self.main_container.content = ft.Container(
            content=ft.Column(
                [
                    ft.Container(
                        content=form_content,
                        expand=True,
                    ),
                    ft.Container(
                        content=ft.Row(
                            [
                                ft.FilledButton(
                                    "Отмена",
                                    bgcolor=COLORS["danger_red"],
                                    color=COLORS["white"],
                                    on_click=lambda e: self._cancel_add()
                                ),
                                ft.FilledButton(
                                    "Добавить",
                                    bgcolor=COLORS["add_btn"],
                                    on_click=lambda e: self._add_sale()
                                ),
                            ],
                            alignment=ft.MainAxisAlignment.CENTER,
                            spacing=10,
                        ),
                        padding=ft.Padding(top=10, bottom=0),
                    ),
                ],
                spacing=0,
                expand=True,
            ),
            padding=20,
            expand=True,
        )
        self.page.update()

    def _refresh_manager_label(self, e):
        if self.sale_manager_label:
            self.sale_manager_label.value = f"👤 Продавец: {self.current_manager}"
            self.page.update()

    def _add_sale(self):
        try:
            tariff_name = self.tariff_drop.value
            tariff = get_tariff_by_name(db, tariff_name)
            quantity = int(self.qty_field.value) if self.qty_field.value else 1

            if tariff:
                total_price = tariff.get('price', 0) * quantity
                db.add_sale(
                    tariff_name,
                    tariff.get('operator', ''),
                    tariff.get('service_type', ''),
                    tariff.get('gb', 0),
                    tariff.get('minutes', 0),
                    tariff.get('price', 0),
                    quantity,
                    total_price,
                    self.current_manager,
                    self.date_field.value,
                    self.pay_drop.value,
                    self.status_drop.value
                )
                self._back_to_main()
                self._show_snack(f"Продажа добавлена. Продавец: {self.current_manager}")
        except Exception as e:
            self._show_snack(f"Ошибка: {str(e)}")

    def _cancel_add(self):
        self._back_to_main()
        self._show_snack("Добавление отменено")

    def show_settings(self):
        self.current_screen = "settings"

        self.settings_tab.bgcolor = COLORS["button_active"]
        self.settings_tab.content.controls[1].color = COLORS["white"]
        self.tariff_tab.bgcolor = COLORS["button_inactive"]
        self.tariff_tab.content.controls[1].color = COLORS["gray"]
        self.sale_tab.bgcolor = COLORS["button_inactive"]
        self.sale_tab.content.controls[1].color = COLORS["gray"]

        self.manager_dropdown = ft.Dropdown(
            label="Выберите продавца",
            options=[ft.dropdown.Option(m) for m in MANAGERS],
            value=self.current_manager,
            width=300,
            bgcolor=COLORS["bg_input"],
            color=COLORS["white"],
        )

        def on_manager_change(e):
            if self.manager_dropdown.value:
                self.current_manager = self.manager_dropdown.value
                self._show_snack(f"Продавец изменен на {self.current_manager}")
                self.show_settings()

        self.manager_dropdown.on_change = on_manager_change

        self.report_dropdown = ft.Dropdown(
            label="Выберите категорию",
            options=[
                ft.dropdown.Option("Тарифам"),
                ft.dropdown.Option("Продавцам"),
                ft.dropdown.Option("Операторам"),
                ft.dropdown.Option("Статусам"),
                ft.dropdown.Option("Типам оплаты"),
            ],
            value="Тарифам",
            width=300,
            bgcolor=COLORS["bg_input"],
            color=COLORS["white"],
        )

        self.format_dropdown = ft.Dropdown(
            label="Формат отчета",
            options=[
                ft.dropdown.Option("Просмотр"),
                ft.dropdown.Option("XLSX"),
                ft.dropdown.Option("DOCX"),
            ],
            value="Просмотр",
            width=200,
            bgcolor=COLORS["bg_input"],
            color=COLORS["white"],
        )

        current_manager_text = ft.Text(f"Текущий продавец: {self.current_manager}", size=14, color=COLORS["gray"])

        settings_content = ft.Column(
            [
                ft.Text("⚙️ Настройки", size=24, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                ft.Divider(height=20),
                ft.Text("👤 Учетная запись", size=18, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                current_manager_text,
                self.manager_dropdown,
                ft.Container(
                    content=ft.Text("✅ Применить продавца", size=14, color=COLORS["white"]),
                    bgcolor=COLORS["accent_green"],
                    border_radius=8,
                    padding=ft.Padding(left=15, right=15, top=8, bottom=8),
                    on_click=self._apply_manager,
                ),
                ft.Divider(height=20),
                ft.Text("📊 Отчеты", size=18, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                ft.Row([self.report_dropdown, self.format_dropdown], spacing=10, wrap=True),
                ft.Container(
                    content=ft.Text("📄 Сформировать отчет", size=14, color=COLORS["white"]),
                    bgcolor=COLORS["accent_green"],
                    border_radius=8,
                    padding=ft.Padding(left=15, right=15, top=8, bottom=8),
                    on_click=self._generate_report,
                ),
                ft.Divider(height=20),
                ft.Text("🔄 Данные", size=18, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                ft.Row(
                    [
                        ft.Container(
                            content=ft.Text("Обновить данные", size=14, color=COLORS["white"]),
                            bgcolor=COLORS["blue"],
                            border_radius=8,
                            padding=ft.Padding(left=15, right=15, top=8, bottom=8),
                            on_click=self.refresh_data,
                        ),
                        ft.Container(
                            content=ft.Text("Очистить все продажи", size=14, color=COLORS["white"]),
                            bgcolor=COLORS["delete_btn"],
                            border_radius=8,
                            padding=ft.Padding(left=15, right=15, top=8, bottom=8),
                            on_click=self.clear_all_sales,
                        ),
                    ],
                    spacing=10,
                    wrap=True,
                ),
                ft.Divider(height=20),
                ft.Text("ℹ️ О программе", size=18, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text("Учет продаж тарифов", size=16, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                            ft.Text("Версия: 1.0.0", size=14, color=COLORS["gray"]),
                            ft.Text("Разработано для учета продаж мобильных тарифов", size=12, color=COLORS["gray"]),
                            ft.Text("Данные хранятся локально в файле data.json", size=12, color=COLORS["gray"]),
                        ],
                        spacing=5,
                    ),
                    bgcolor=COLORS["bg_card"],
                    border_radius=10,
                    padding=15,
                ),
                ft.Divider(height=20),
                ft.Text("📖 Справка", size=18, weight=ft.FontWeight.BOLD, color=COLORS["white"]),
                ft.Container(
                    content=ft.Column(
                        [
                            ft.Text("Как работает программа:", size=14, weight=ft.FontWeight.BOLD,
                                    color=COLORS["white"]),
                            ft.Text("📋 Тарифы - просмотр, добавление, редактирование и удаление тарифов", size=12,
                                    color=COLORS["gray"]),
                            ft.Text("💰 Продажи - просмотр, добавление, редактирование и удаление продаж", size=12,
                                    color=COLORS["gray"]),
                            ft.Text("🔄 Изменение статуса - переключение между 'Оплачено' и 'Неоплачено'", size=12,
                                    color=COLORS["gray"]),
                            ft.Text("👤 Учетная запись - выбор текущего продавца для новых продаж", size=12,
                                    color=COLORS["gray"]),
                            ft.Text("📊 Отчеты - формирование отчетов по различным категориям", size=12,
                                    color=COLORS["gray"]),
                            ft.Text("🔍 Поиск - поиск по названию тарифа или продажи", size=12, color=COLORS["gray"]),
                            ft.Text("⚙️ Фильтры - фильтрация по оператору, услуге, статусу и другим параметрам",
                                    size=12, color=COLORS["gray"]),
                        ],
                        spacing=5,
                    ),
                    bgcolor=COLORS["bg_card"],
                    border_radius=10,
                    padding=15,
                ),
            ],
            spacing=10,
            scroll=ft.ScrollMode.ADAPTIVE,
            expand=True,
        )

        self.main_container.content = ft.Container(
            content=settings_content,
            padding=20,
            expand=True,
        )
        self.page.update()

    def _apply_manager(self, e):
        if self.manager_dropdown and self.manager_dropdown.value:
            self.current_manager = self.manager_dropdown.value
            self._show_snack(f"✅ Продавец применен: {self.current_manager}")
            self.show_settings()

    def _generate_report(self, e):
        if self.report_dropdown is None or self.format_dropdown is None:
            self._show_snack("Ошибка: элементы отчета не инициализированы")
            return

        report_type = self.report_dropdown.value
        format_type = self.format_dropdown.value if self.format_dropdown else "Просмотр"

        if not report_type:
            self._show_snack("Ошибка: выберите категорию")
            return

        sales = db.get_sales()

        if not sales:
            self._show_snack("Нет данных для отчета")
            return

        report_data = self._collect_report_data(report_type, sales)

        if not report_data:
            self._show_snack("Нет данных для отчета")
            return

        self._pending_report = {
            'type': report_type,
            'data': report_data,
            'format': format_type
        }

        if format_type != "Просмотр":
            self._show_save_file_dialog()
        else:
            self._show_report_dialog(report_type, report_data)

    def _show_save_file_dialog(self):
        if self._pending_report is None:
            return

        format_type = self._pending_report['format']

        ext_map = {
            "XLSX": ".xlsx",
            "DOCX": ".docx",
        }
        ext = ext_map.get(format_type, ".xlsx")

        self.report_filename_field = ft.TextField(
            label="Имя файла",
            value=f"report_{self._pending_report['type']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            width=350,
            bgcolor=COLORS["bg_input"],
            color=COLORS["white"],
        )

        dialog = ft.AlertDialog(
            title=ft.Text("💾 Сохранение отчета", size=18, color=COLORS["white"]),
            content=ft.Container(
                content=ft.Column(
                    [
                        ft.Text(f"Формат: {format_type}", size=14, color=COLORS["gray"]),
                        self.report_filename_field,
                        ft.Text(f"Будет сохранен как: {self.report_filename_field.value}{ext}", size=12,
                                color=COLORS["gray"]),
                    ],
                    spacing=10,
                ),
                width=400,
                padding=10,
            ),
            actions=[
                ft.FilledButton(
                    "Отмена",
                    bgcolor=COLORS["danger_red"],
                    color=COLORS["white"],
                    on_click=lambda e: self._close_dialog(dialog),
                ),
                ft.FilledButton(
                    "Сохранить",
                    bgcolor=COLORS["accent_green"],
                    on_click=lambda e: self._save_report_with_filename(
                        self.report_filename_field.value, ext, dialog
                    ),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.CENTER,
        )

        self.current_dialog = dialog
        self.page.dialog = dialog
        dialog.open = True
        self.page.update()

    def _save_report_with_filename(self, filename, ext, dialog):
        if self._pending_report is None:
            self._close_dialog(dialog)
            return

        if not filename or filename.strip() == "":
            filename = f"report_{self._pending_report['type']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        filename = filename.strip()
        if not filename.endswith(ext):
            filename += ext

        self._close_dialog(dialog)

        format_type = self._pending_report['format']
        report_type = self._pending_report['type']
        report_data = self._pending_report['data']

        if format_type == "XLSX":
            self._export_to_excel(report_type, report_data, filename)
        elif format_type == "DOCX":
            self._export_to_docx(report_type, report_data, filename)

        self._pending_report = None

    def _collect_report_data(self, report_type, sales):
        report_data = {}

        if report_type == "Тарифам":
            for sale in sales:
                name = sale.get('tariff_name', 'Без названия')
                if name not in report_data:
                    report_data[name] = {
                        'total': 0,
                        'count': 0,
                        'operator': sale.get('operator', ''),
                        'sales': []
                    }
                report_data[name]['total'] += sale.get('total_price', 0)
                report_data[name]['count'] += 1
                report_data[name]['sales'].append(sale)

        elif report_type == "Продавцам":
            for sale in sales:
                manager = sale.get('manager', 'Неизвестный')
                if manager not in report_data:
                    report_data[manager] = {
                        'total': 0,
                        'count': 0,
                        'tariffs': {},
                        'sales': []
                    }
                report_data[manager]['total'] += sale.get('total_price', 0)
                report_data[manager]['count'] += 1
                report_data[manager]['sales'].append(sale)

                tariff_name = sale.get('tariff_name', 'Без названия')
                if tariff_name not in report_data[manager]['tariffs']:
                    report_data[manager]['tariffs'][tariff_name] = 0
                report_data[manager]['tariffs'][tariff_name] += sale.get('total_price', 0)

        elif report_type == "Операторам":
            for sale in sales:
                operator = sale.get('operator', 'Неизвестный')
                if operator not in report_data:
                    report_data[operator] = {
                        'total': 0,
                        'count': 0,
                        'sales': []
                    }
                report_data[operator]['total'] += sale.get('total_price', 0)
                report_data[operator]['count'] += 1
                report_data[operator]['sales'].append(sale)

        elif report_type == "Статусам":
            for sale in sales:
                status = sale.get('status', 'Неизвестный')
                if status not in report_data:
                    report_data[status] = {
                        'total': 0,
                        'count': 0,
                        'sales': []
                    }
                report_data[status]['total'] += sale.get('total_price', 0)
                report_data[status]['count'] += 1
                report_data[status]['sales'].append(sale)

        elif report_type == "Типам оплаты":
            for sale in sales:
                pay_type = sale.get('pay_type', 'Неизвестный')
                if pay_type not in report_data:
                    report_data[pay_type] = {
                        'total': 0,
                        'count': 0,
                        'sales': []
                    }
                report_data[pay_type]['total'] += sale.get('total_price', 0)
                report_data[pay_type]['count'] += 1
                report_data[pay_type]['sales'].append(sale)

        return report_data

    def _export_to_excel(self, report_type, report_data, filename=None):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment, PatternFill
            from openpyxl.utils import get_column_letter
        except ImportError:
            self._show_snack("Установите openpyxl: pip install openpyxl")
            return

        wb = Workbook()
        ws = wb.active
        ws.title = f"Отчет_{report_type}"

        headers = ["№", "Категория", "Сумма (₽)", "Количество", "Детали"]
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")

        row = 2
        for idx, (name, data) in enumerate(sorted(report_data.items(), key=lambda x: x[1]['total'], reverse=True), 1):
            ws.cell(row=row, column=1, value=idx)
            ws.cell(row=row, column=2, value=name)
            ws.cell(row=row, column=3, value=data['total'])
            ws.cell(row=row, column=4, value=data['count'])

            details = ""
            if report_type == "Продавцам" and 'tariffs' in data:
                tariffs_sorted = sorted(data['tariffs'].items(), key=lambda x: x[1], reverse=True)
                details = "Тарифы: " + ", ".join([f"{t}: {v}₽" for t, v in tariffs_sorted[:3]])
                if len(tariffs_sorted) > 3:
                    details += f" и еще {len(tariffs_sorted) - 3}"

            ws.cell(row=row, column=5, value=details)
            row += 1

        total_sum = sum(data['total'] for data in report_data.values())
        ws.cell(row=row, column=2, value="ИТОГО:")
        ws.cell(row=row, column=3, value=total_sum)
        ws.cell(row=row, column=3).font = Font(bold=True)

        for col in range(1, 6):
            column_letter = get_column_letter(col)
            max_length = 0
            for cell in ws[column_letter]:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

        if filename is None:
            filename = f"report_{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        elif not filename.endswith('.xlsx'):
            filename += '.xlsx'

        filepath = os.path.join(os.getcwd(), filename)
        wb.save(filepath)

        self._show_snack(f"✅ Отчет сохранен: {filename}")

    def _export_to_docx(self, report_type, report_data, filename=None):
        try:
            from docx import Document
            from docx.shared import Inches, Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH
        except ImportError:
            self._show_snack("Установите python-docx: pip install python-docx")
            return

        doc = Document()

        title = doc.add_heading(f'Отчет по {report_type}', 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph(f'Дата формирования: {datetime.now().strftime("%Y-%m-%d %H:%M")}')
        doc.add_paragraph()

        total = sum(data['total'] for data in report_data.values())
        doc.add_paragraph(f'Всего: {total} ₽')
        doc.add_paragraph()

        doc.add_heading('Детализация', level=1)

        table = doc.add_table(rows=1, cols=4)
        table.style = 'Table Grid'
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = '№'
        hdr_cells[1].text = 'Категория'
        hdr_cells[2].text = 'Сумма (₽)'
        hdr_cells[3].text = 'Количество'

        for idx, (name, data) in enumerate(sorted(report_data.items(), key=lambda x: x[1]['total'], reverse=True), 1):
            row_cells = table.add_row().cells
            row_cells[0].text = str(idx)
            row_cells[1].text = name
            row_cells[2].text = str(data['total'])
            row_cells[3].text = str(data['count'])

        doc.add_paragraph()
        doc.add_paragraph(f'Итого: {total} ₽')

        if filename is None:
            filename = f"report_{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
        elif not filename.endswith('.docx'):
            filename += '.docx'

        filepath = os.path.join(os.getcwd(), filename)
        doc.save(filepath)
        self._show_snack(f"✅ Отчет сохранен: {filename}")

    def _show_report_dialog(self, report_type, report_data):
        if not report_data:
            self._show_snack("Нет данных для отчета")
            return

        sorted_data = sorted(report_data.items(), key=lambda x: x[1]['total'], reverse=True)

        total = sum(data['total'] for data in report_data.values())
        report_text = f"📊 Отчет по {report_type}\n\n"
        report_text += f"Всего: {total} ₽\n"
        report_text += "─" * 30 + "\n\n"

        for name, data in sorted_data:
            report_text += f"{name}: {data['total']} ₽ ({data['count']} шт)\n"
            if report_type == "Продавцам" and 'tariffs' in data:
                tariffs_sorted = sorted(data['tariffs'].items(), key=lambda x: x[1], reverse=True)
                for t, v in tariffs_sorted[:3]:
                    report_text += f"  └ {t}: {v} ₽\n"
                if len(tariffs_sorted) > 3:
                    report_text += f"  └ и еще {len(tariffs_sorted) - 3} тарифов\n"

        dialog = ft.AlertDialog(
            title=ft.Text(f"📊 Отчет по {report_type}", size=18),
            content=ft.Container(
                content=ft.Text(report_text, size=14, color=COLORS["white"]),
                width=350,
                height=400,
                bgcolor=COLORS["bg_card"],
                border_radius=10,
                padding=15,
            ),
            actions=[
                ft.FilledButton(
                    "Закрыть",
                    bgcolor=COLORS["gray"],
                    on_click=lambda e: self._close_dialog(dialog),
                ),
            ],
            actions_alignment=ft.MainAxisAlignment.CENTER,
        )

        self.current_dialog = dialog
        self.page.dialog = dialog
        dialog.open = True
        self.page.update()

    def _close_dialog(self, dialog):
        if dialog:
            dialog.open = False
            self.current_dialog = None
            self.page.update()

    def _back_to_main(self):
        self.current_screen = "main"
        self.current_item = None
        self.current_action = None
        self.temp_data = {}
        self.load_data()

    def show_filters(self, e):
        filter_dialog = self._build_filter_dialog()
        self.current_dialog = filter_dialog
        self.page.dialog = filter_dialog
        filter_dialog.open = True
        self.page.update()

    def _build_filter_dialog(self):
        filter_content = ft.Column([ft.Text("🎯 Фильтры", size=20, weight=ft.FontWeight.BOLD)], spacing=10, width=350)

        if self.current_mode == "tariffs":
            op_drop = self._create_filter_dropdown("Оператор", OPERATORS)
            srv_drop = self._create_filter_dropdown("Услуга", SERVICES)
            period_drop = self._create_filter_dropdown("Период", PERIODS)
            filter_content.controls.extend([op_drop, srv_drop, period_drop])

            dialog = ft.AlertDialog(
                title=ft.Text("Фильтры"),
                content=filter_content,
                actions=[
                    ft.Row(
                        [
                            ft.FilledButton(
                                "Применить",
                                on_click=lambda e: self._apply_filters(op_drop, srv_drop, period_drop, None, None,
                                                                       dialog)
                            ),
                            ft.OutlinedButton(
                                "Сбросить",
                                on_click=lambda e: self._clear_filters(dialog)
                            ),
                            ft.OutlinedButton(
                                "Закрыть",
                                on_click=lambda e: self._close_dialog(dialog)
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.END,
                        spacing=10,
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )
        else:
            op_drop = self._create_filter_dropdown("Оператор", OPERATORS)
            mgr_drop = self._create_filter_dropdown("Менеджер", MANAGERS)
            status_drop = self._create_filter_dropdown("Статус", STATUSES)
            filter_content.controls.extend([op_drop, mgr_drop, status_drop])

            dialog = ft.AlertDialog(
                title=ft.Text("Фильтры"),
                content=filter_content,
                actions=[
                    ft.Row(
                        [
                            ft.FilledButton(
                                "Применить",
                                on_click=lambda e: self._apply_filters(op_drop, None, None, mgr_drop, status_drop,
                                                                       dialog)
                            ),
                            ft.OutlinedButton(
                                "Сбросить",
                                on_click=lambda e: self._clear_filters(dialog)
                            ),
                            ft.OutlinedButton(
                                "Закрыть",
                                on_click=lambda e: self._close_dialog(dialog)
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.END,
                        spacing=10,
                    ),
                ],
                actions_alignment=ft.MainAxisAlignment.END,
            )

        return dialog

    def _create_filter_dropdown(self, label, options):
        return ft.Dropdown(
            label=label,
            options=[ft.dropdown.Option("Все")] + [ft.dropdown.Option(o) for o in options],
            value="Все",
            width=300,
        )

    def _apply_filters(self, op_drop, srv_drop, period_drop, mgr_drop, status_drop, dialog):
        for key in ['operator', 'service_type', 'period', 'manager', 'status']:
            self.filters.pop(key, None)

        if op_drop and op_drop.value != "Все":
            self.filters['operator'] = op_drop.value
        if srv_drop and srv_drop.value != "Все":
            self.filters['service_type'] = srv_drop.value
        if period_drop and period_drop.value != "Все":
            self.filters['period'] = period_drop.value
        if mgr_drop and mgr_drop.value != "Все":
            self.filters['manager'] = mgr_drop.value
        if status_drop and status_drop.value != "Все":
            self.filters['status'] = status_drop.value

        self._close_dialog(dialog)
        self.load_data()

    def _clear_filters(self, dialog=None):
        self.filters = {}
        self.search_field.value = ""
        if dialog:
            self._close_dialog(dialog)
        self.load_data()

    def clear_all_sales(self, e):
        db.clear_all_sales()
        self._show_snack("Все продажи удалены")
        self.load_data()
        if self.current_dialog:
            self._close_dialog(self.current_dialog)
        self.page.update()

    def refresh_data(self, e=None):
        self.load_data()
        self._show_snack("Данные обновлены")
        if self.current_screen == "settings":
            self.show_settings()

    def _show_snack(self, message):
        self.page.snack_bar = ft.SnackBar(ft.Text(message))
        self.page.snack_bar.open = True
        self.page.update()