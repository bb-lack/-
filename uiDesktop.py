import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from core import COLORS, apply_filters, init_test_data
from db import db
from treeLog import TreeHandler
from datetime import datetime
import os


class DesktopUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Учет продаж тарифов")
        self.root.state('zoomed')
        self.root.configure(bg=COLORS["bg"])
        self.current_view = "tariffs"
        self.filters_visible = False
        self.filter_vars = {}
        self.tariff_handler = None
        self.sales_handler = None

        self.report_type_var = tk.StringVar(value="Тарифам")
        self.report_format_var = tk.StringVar(value="Просмотр")

        self.create_menu()
        self.create_header()
        self.create_main_content()
        self.create_filters()
        self.create_report_panel()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.show_tariffs()

    def create_menu(self):
        main_menu = tk.Menu(self.root)
        self.root.config(menu=main_menu)
        menu = tk.Menu(main_menu, tearoff=0)
        main_menu.add_cascade(label="Файл", menu=menu)
        menu.add_command(label="Обновить данные", command=self.refresh_data)
        menu.add_command(label="Выход", command=self.on_closing)

        menu = tk.Menu(main_menu, tearoff=0)
        main_menu.add_cascade(label="Справка", menu=menu)
        menu.add_command(label="О программе", command=self.show_about)

    def create_header(self):
        self.header_frame = tk.Frame(self.root, bg=COLORS["header_bg"], height=80)
        self.header_frame.pack(fill=tk.X, pady=(0, 0))
        self.header_frame.pack_propagate(False)

        logo_label = tk.Label(self.header_frame, text="📄", font=("Arial", 32),
                              bg=COLORS["header_bg"], fg=COLORS["white"])
        logo_label.pack(side=tk.LEFT, padx=(20, 10), pady=10)

        title_label = tk.Label(self.header_frame, text="Учет продаж тарифов", font=("Arial", 24, "bold"),
                               bg=COLORS["header_bg"], fg=COLORS["white"])
        title_label.pack(side=tk.LEFT, pady=10)

        right_buttons_frame = tk.Frame(self.header_frame, bg=COLORS["header_bg"])
        right_buttons_frame.pack(side=tk.RIGHT, padx=20, pady=10)

        self.tariff_btn = tk.Button(right_buttons_frame, text="Справочник тарифов", command=self.show_tariffs,
                                    font=("Arial", 10), bg=COLORS["blue"], fg=COLORS["white"],
                                    relief=tk.FLAT, padx=12, pady=5, cursor="hand2")
        self.tariff_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.journal_btn = tk.Button(right_buttons_frame, text="Журнал продаж", command=self.show_sales,
                                     font=("Arial", 10), bg=COLORS["gray"], fg=COLORS["white"],
                                     relief=tk.FLAT, padx=12, pady=5, cursor="hand2")
        self.journal_btn.pack(side=tk.LEFT, padx=(0, 5))

        self.toggle_btn = tk.Button(right_buttons_frame, text="▼", command=self.toggle_filters,
                                    font=("Arial", 16), bg=COLORS["header_bg"], fg=COLORS["white"],
                                    relief=tk.FLAT, padx=5, pady=5, cursor="hand2")
        self.toggle_btn.pack(side=tk.LEFT)

    def toggle_filters(self):
        if self.filters_visible:
            self.filters_frame.pack_forget()
            self.toggle_btn.config(text="▼")
            self.filters_visible = False
        else:
            self.filters_frame.pack(fill=tk.X, padx=0, pady=0, before=self.main_content_frame)
            self.toggle_btn.config(text="▲")
            self.filters_visible = True

    def create_filters(self):
        self.filters_frame = tk.Frame(self.root, bg=COLORS["bg_input"], relief=tk.GROOVE, bd=1)

        main_container = tk.Frame(self.filters_frame, bg=COLORS["bg_input"])
        main_container.pack(fill=tk.X, padx=10, pady=5)

        left_frame = tk.Frame(main_container, bg=COLORS["bg_input"])
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        right_frame = tk.Frame(main_container, bg=COLORS["bg_input"])
        right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=(15, 0))

        radio_container = tk.Frame(right_frame, bg=COLORS["bg_input"])
        radio_container.pack(side=tk.LEFT, fill=tk.Y)

        period_var = tk.StringVar(value="")
        period_var.trace_add('write', lambda *args: self.safe_apply_filters())
        self.filter_vars["period"] = period_var

        status_var = tk.StringVar(value="")
        status_var.trace_add('write', lambda *args: self.safe_apply_filters())
        self.filter_vars["status"] = status_var

        radio_frame = tk.Frame(radio_container, bg=COLORS["bg_input"])
        radio_frame.pack(fill=tk.X, pady=2)

        left_radio = tk.Frame(radio_frame, bg=COLORS["bg_input"])
        left_radio.pack(side=tk.LEFT, padx=(5, 0))

        for val in ["", "В месяц", "В день"]:
            rb = tk.Radiobutton(left_radio, text=val if val else "Все", variable=period_var, value=val,
                                bg=COLORS["bg_input"], font=("Arial", 8), indicatoron=1, fg=COLORS["white"],
                                selectcolor=COLORS["bg_input"])
            rb.pack(anchor=tk.W, pady=0)

        right_radio = tk.Frame(radio_frame, bg=COLORS["bg_input"])
        right_radio.pack(side=tk.LEFT, padx=(15, 0))

        for val in ["", "Оплачено", "Неоплачено"]:
            rb = tk.Radiobutton(right_radio, text=val if val else "Все", variable=status_var, value=val,
                                bg=COLORS["bg_input"], font=("Arial", 8), indicatoron=1, fg=COLORS["white"],
                                selectcolor=COLORS["bg_input"])
            rb.pack(anchor=tk.W, pady=0)

        clear_btn = tk.Button(right_frame, text="✕", command=self.clear_filters,
                              bg=COLORS["danger_red"], fg=COLORS["white"],
                              relief=tk.FLAT, font=("Arial", 12, "bold"), width=3, height=3)
        clear_btn.pack(side=tk.LEFT, padx=(10, 0), fill=tk.Y)

        row1 = tk.Frame(left_frame, bg=COLORS["bg_input"])
        row1.pack(fill=tk.X, pady=2)

        range_blocks = [
            ("ГБ:", "gb_from", "gb_to"),
            ("Мин:", "min_from", "min_to"),
            ("Цена:", "price_from", "price_to"),
            ("Кол-во:", "qty_from", "qty_to"),
            ("Сумма:", "total_from", "total_to")
        ]

        for label, v1, v2 in range_blocks:
            block = tk.Frame(row1, bg=COLORS["bg_input"])
            block.pack(side=tk.LEFT, padx=3, expand=True, fill=tk.X)
            tk.Label(block, text=label, bg=COLORS["bg_input"], font=("Arial", 9), fg=COLORS["white"]).pack(side=tk.LEFT)

            var1 = tk.StringVar()
            var1.trace_add('write', lambda *args: self.safe_apply_filters())
            self.filter_vars[v1] = var1
            tk.Entry(block, textvariable=var1, width=5, bg=COLORS["bg_input"], fg=COLORS["white"],
                     insertbackground=COLORS["white"]).pack(side=tk.LEFT, padx=2)

            tk.Label(block, text="-", bg=COLORS["bg_input"], font=("Arial", 9), fg=COLORS["white"]).pack(side=tk.LEFT)

            var2 = tk.StringVar()
            var2.trace_add('write', lambda *args: self.safe_apply_filters())
            self.filter_vars[v2] = var2
            tk.Entry(block, textvariable=var2, width=5, bg=COLORS["bg_input"], fg=COLORS["white"],
                     insertbackground=COLORS["white"]).pack(side=tk.LEFT, padx=2)

        row2 = tk.Frame(left_frame, bg=COLORS["bg_input"])
        row2.pack(fill=tk.X, pady=2)

        combo_configs = [
            ("operator", ["МТС", "Билайн", "Мегафон", "Tele2"]),
            ("service_type", ["Мобильная связь", "Интернет", "ТВ"]),
            ("manager", ["Иванов А.", "Петров Б.", "Сидорова В.", "Козлов Г.", "Морозова Д."]),
            ("pay_type", ["Наличные", "Карта", "Перевод"])
        ]

        for var_key, values in combo_configs:
            block = tk.Frame(row2, bg=COLORS["bg_input"])
            block.pack(side=tk.LEFT, padx=3, expand=True, fill=tk.X)
            var = tk.StringVar(value="Все")
            var.trace_add('write', lambda *args: self.safe_apply_filters())
            self.filter_vars[var_key] = var
            display_values = ["Все"] + values
            cb = ttk.Combobox(block, textvariable=var, values=display_values, width=12, state="readonly")
            cb.pack(side=tk.LEFT, padx=2)
            cb.set("Все")

        row3 = tk.Frame(left_frame, bg=COLORS["bg_input"])
        row3.pack(fill=tk.X, pady=2)

        search_block = tk.Frame(row3, bg=COLORS["bg_input"])
        search_block.pack(side=tk.LEFT, padx=3, fill=tk.X, expand=True)

        search_var = tk.StringVar()
        search_var.trace_add('write', lambda *args: self.safe_apply_filters())
        self.filter_vars["search"] = search_var
        tk.Entry(search_block, textvariable=search_var, width=150, bg=COLORS["bg_input"], fg=COLORS["white"],
                 insertbackground=COLORS["white"]).pack(side=tk.LEFT, fill=tk.X, expand=True)

    def create_report_panel(self):
        report_frame = tk.Frame(self.root, bg=COLORS["header_bg"], height=50)
        report_frame.pack(fill=tk.X, pady=(0, 0))
        report_frame.pack_propagate(False)

        tk.Label(report_frame, text="📊 Отчеты:", font=("Arial", 12, "bold"),
                 bg=COLORS["header_bg"], fg=COLORS["white"]).pack(side=tk.LEFT, padx=(20, 10), pady=10)

        report_types = ["Тарифам", "Продавцам", "Операторам", "Статусам", "Типам оплаты"]
        report_cb = ttk.Combobox(report_frame, textvariable=self.report_type_var,
                                 values=report_types, width=15, state="readonly")
        report_cb.pack(side=tk.LEFT, padx=5, pady=10)
        report_cb.set("Тарифам")

        format_types = ["Просмотр", "XLSX", "DOCX"]
        format_cb = ttk.Combobox(report_frame, textvariable=self.report_format_var,
                                 values=format_types, width=10, state="readonly")
        format_cb.pack(side=tk.LEFT, padx=5, pady=10)
        format_cb.set("Просмотр")

        generate_btn = tk.Button(report_frame, text="📄 Сформировать отчет",
                                 command=self.generate_report,
                                 font=("Arial", 10), bg=COLORS["accent_green"], fg=COLORS["white"],
                                 relief=tk.FLAT, padx=15, pady=5, cursor="hand2")
        generate_btn.pack(side=tk.LEFT, padx=10, pady=10)

    def safe_apply_filters(self):
        if self.tariff_handler is not None and self.sales_handler is not None:
            self.apply_filters()

    def apply_filters(self):
        filters = {}
        for key, var in self.filter_vars.items():
            if isinstance(var, tk.StringVar):
                val = var.get().strip()
                if val and val != "Все":
                    filters[key] = val

        if self.current_view == "tariffs":
            self.tariff_handler.apply_filters(filters)
        else:
            self.sales_handler.apply_filters(filters)

    def clear_filters(self):
        for var in self.filter_vars.values():
            if isinstance(var, tk.StringVar):
                var.set("")
        self.apply_filters()

    def create_main_content(self):
        self.main_content_frame = tk.Frame(self.root, bg=COLORS["tree_bg"])
        self.main_content_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        self.main_content_frame.grid_rowconfigure(0, weight=1)
        self.main_content_frame.grid_columnconfigure(0, weight=1)

        self.tariff_handler = TreeHandler(self.main_content_frame, mode="tariffs",
                                          update_status_callback=self.update_status)
        self.sales_handler = TreeHandler(self.main_content_frame, mode="sales",
                                         update_status_callback=self.update_status)
        self.sales_handler.frame.pack_forget()

    def update_status(self, msg):
        self.root.title(f"Учет продаж тарифов - {msg}")

    def show_tariffs(self):
        self.current_view = "tariffs"
        self.sales_handler.frame.pack_forget()
        self.tariff_handler.frame.pack(fill=tk.BOTH, expand=True)
        self.tariff_handler.refresh()
        self.tariff_btn.config(bg=COLORS["blue"])
        self.journal_btn.config(bg=COLORS["gray"])
        self.apply_filters()

    def show_sales(self):
        self.current_view = "sales"
        self.tariff_handler.frame.pack_forget()
        self.sales_handler.frame.pack(fill=tk.BOTH, expand=True)
        self.sales_handler.refresh()
        self.journal_btn.config(bg=COLORS["blue"])
        self.tariff_btn.config(bg=COLORS["gray"])
        self.apply_filters()

    def refresh_data(self):
        self.tariff_handler.refresh()
        self.sales_handler.refresh()
        messagebox.showinfo("Обновление", "Данные обновлены")

    def show_about(self):
        messagebox.showinfo("О программе", "Учет продаж тарифов\nВерсия 1.0")

    def generate_report(self):
        report_type = self.report_type_var.get()
        format_type = self.report_format_var.get()

        sales = db.get_sales()
        if not sales:
            messagebox.showwarning("Отчет", "Нет данных для отчета")
            return

        report_data = self._collect_report_data(report_type, sales)
        if not report_data:
            messagebox.showwarning("Отчет", "Нет данных для отчета")
            return

        if format_type == "Просмотр":
            self._show_report_dialog(report_type, report_data)
        else:
            self._export_report(report_type, report_data, format_type)

    def _collect_report_data(self, report_type, sales):
        report_data = {}

        if report_type == "Тарифам":
            for sale in sales:
                name = sale.get('tariff_name', 'Без названия')
                if name not in report_data:
                    report_data[name] = {'total': 0, 'count': 0}
                report_data[name]['total'] += sale.get('total_price', 0)
                report_data[name]['count'] += 1

        elif report_type == "Продавцам":
            for sale in sales:
                manager = sale.get('manager', 'Неизвестный')
                if manager not in report_data:
                    report_data[manager] = {'total': 0, 'count': 0, 'tariffs': {}}
                report_data[manager]['total'] += sale.get('total_price', 0)
                report_data[manager]['count'] += 1
                tariff_name = sale.get('tariff_name', 'Без названия')
                if tariff_name not in report_data[manager]['tariffs']:
                    report_data[manager]['tariffs'][tariff_name] = 0
                report_data[manager]['tariffs'][tariff_name] += sale.get('total_price', 0)

        elif report_type == "Операторам":
            for sale in sales:
                operator = sale.get('operator', 'Неизвестный')
                if operator not in report_data:
                    report_data[operator] = {'total': 0, 'count': 0}
                report_data[operator]['total'] += sale.get('total_price', 0)
                report_data[operator]['count'] += 1

        elif report_type == "Статусам":
            for sale in sales:
                status = sale.get('status', 'Неизвестный')
                if status not in report_data:
                    report_data[status] = {'total': 0, 'count': 0}
                report_data[status]['total'] += sale.get('total_price', 0)
                report_data[status]['count'] += 1

        elif report_type == "Типам оплаты":
            for sale in sales:
                pay_type = sale.get('pay_type', 'Неизвестный')
                if pay_type not in report_data:
                    report_data[pay_type] = {'total': 0, 'count': 0}
                report_data[pay_type]['total'] += sale.get('total_price', 0)
                report_data[pay_type]['count'] += 1

        return report_data

    def _show_report_dialog(self, report_type, report_data):
        top = tk.Toplevel(self.root)
        top.title(f"📊 Отчет по {report_type}")
        top.geometry("500x400")
        top.configure(bg=COLORS["bg"])
        top.transient(self.root)
        top.grab_set()

        main_frame = tk.Frame(top, bg=COLORS["bg"])
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        text_widget = tk.Text(main_frame, bg=COLORS["bg_card"], fg=COLORS["white"],
                              font=("Courier", 10), wrap=tk.WORD)
        text_widget.pack(fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(text_widget)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        text_widget.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=text_widget.yview)

        total = sum(data['total'] for data in report_data.values())
        report_text = f"📊 ОТЧЕТ ПО {report_type.upper()}\n"
        report_text += "=" * 40 + "\n"
        report_text += f"Всего: {total:,} ₽\n"
        report_text += f"Количество продаж: {sum(data['count'] for data in report_data.values())}\n"
        report_text += "=" * 40 + "\n\n"

        sorted_data = sorted(report_data.items(), key=lambda x: x[1]['total'], reverse=True)
        for name, data in sorted_data:
            report_text += f"{name}:\n"
            report_text += f"  Сумма: {data['total']:,} ₽\n"
            report_text += f"  Кол-во: {data['count']}\n"
            if 'tariffs' in data and data['tariffs']:
                report_text += "  Тарифы:\n"
                for t, v in sorted(data['tariffs'].items(), key=lambda x: x[1], reverse=True)[:5]:
                    report_text += f"    {t}: {v:,} ₽\n"
            report_text += "\n"

        text_widget.insert("1.0", report_text)
        text_widget.config(state=tk.DISABLED)

        close_btn = tk.Button(top, text="Закрыть", command=top.destroy,
                              bg=COLORS["gray"], fg=COLORS["white"],
                              relief=tk.FLAT, padx=20, pady=5)
        close_btn.pack(pady=10)

    def _export_report(self, report_type, report_data, format_type):
        try:
            if format_type == "XLSX":
                self._export_to_excel(report_type, report_data)
            elif format_type == "DOCX":
                self._export_to_docx(report_type, report_data)
        except ImportError as e:
            messagebox.showerror("Ошибка", f"Установите необходимые библиотеки:\n{str(e)}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить отчет:\n{str(e)}")

    def _export_to_excel(self, report_type, report_data):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment, PatternFill
            from openpyxl.utils import get_column_letter
        except ImportError:
            messagebox.showerror("Ошибка", "Установите openpyxl:\npip install openpyxl")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile=f"report_{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )

        if not filename:
            return

        wb = Workbook()
        ws = wb.active
        ws.title = f"Отчет_{report_type}"

        headers = ["№", "Категория", "Сумма (₽)", "Количество"]
        if report_type == "Продавцам":
            headers.append("Тарифы")

        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="2C3E50", end_color="2C3E50", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")

        row = 2
        sorted_data = sorted(report_data.items(), key=lambda x: x[1]['total'], reverse=True)
        for idx, (name, data) in enumerate(sorted_data, 1):
            ws.cell(row=row, column=1, value=idx)
            ws.cell(row=row, column=2, value=name)
            ws.cell(row=row, column=3, value=data['total'])
            ws.cell(row=row, column=4, value=data['count'])

            if report_type == "Продавцам" and 'tariffs' in data:
                tariffs_str = ", ".join(
                    [f"{t}: {v}₽" for t, v in sorted(data['tariffs'].items(), key=lambda x: x[1], reverse=True)[:5]])
                if len(data['tariffs']) > 5:
                    tariffs_str += f" (+{len(data['tariffs']) - 5} еще)"
                ws.cell(row=row, column=5, value=tariffs_str)
            row += 1

        total_sum = sum(data['total'] for data in report_data.values())
        ws.cell(row=row, column=2, value="ИТОГО:")
        ws.cell(row=row, column=3, value=total_sum)
        ws.cell(row=row, column=3).font = Font(bold=True)

        for col in range(1, len(headers) + 1):
            column_letter = get_column_letter(col)
            ws.column_dimensions[column_letter].width = 20

        wb.save(filename)
        messagebox.showinfo("Успех", f"Отчет сохранен:\n{os.path.basename(filename)}")

    def _export_to_docx(self, report_type, report_data):
        try:
            from docx import Document
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            from docx.shared import Pt
        except ImportError:
            messagebox.showerror("Ошибка", "Установите python-docx:\npip install python-docx")
            return

        filename = filedialog.asksaveasfilename(
            defaultextension=".docx",
            filetypes=[("Word files", "*.docx")],
            initialfile=f"report_{report_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.docx"
        )

        if not filename:
            return

        doc = Document()

        title = doc.add_heading(f'Отчет по {report_type}', 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER

        doc.add_paragraph(f'Дата формирования: {datetime.now().strftime("%Y-%m-%d %H:%M")}')

        total = sum(data['total'] for data in report_data.values())
        doc.add_paragraph(f'Всего: {total:,} ₽')
        doc.add_paragraph(f'Количество продаж: {sum(data["count"] for data in report_data.values())}')
        doc.add_paragraph()

        doc.add_heading('Детализация', level=1)

        table = doc.add_table(rows=1, cols=4)
        table.style = 'Table Grid'
        hdr_cells = table.rows[0].cells
        hdr_cells[0].text = '№'
        hdr_cells[1].text = 'Категория'
        hdr_cells[2].text = 'Сумма (₽)'
        hdr_cells[3].text = 'Количество'

        if report_type == "Продавцам":
            table = doc.add_table(rows=1, cols=5)
            table.style = 'Table Grid'
            hdr_cells = table.rows[0].cells
            hdr_cells[0].text = '№'
            hdr_cells[1].text = 'Продавец'
            hdr_cells[2].text = 'Сумма (₽)'
            hdr_cells[3].text = 'Количество'
            hdr_cells[4].text = 'Тарифы'

        sorted_data = sorted(report_data.items(), key=lambda x: x[1]['total'], reverse=True)
        for idx, (name, data) in enumerate(sorted_data, 1):
            row_cells = table.add_row().cells
            row_cells[0].text = str(idx)
            row_cells[1].text = name
            row_cells[2].text = f"{data['total']:,}"
            row_cells[3].text = str(data['count'])

            if report_type == "Продавцам" and 'tariffs' in data:
                tariffs_str = ", ".join(
                    [f"{t}: {v}₽" for t, v in sorted(data['tariffs'].items(), key=lambda x: x[1], reverse=True)[:5]])
                if len(data['tariffs']) > 5:
                    tariffs_str += f" (+{len(data['tariffs']) - 5} еще)"
                row_cells[4].text = tariffs_str

        doc.add_paragraph()
        doc.add_paragraph(f'Итого: {total:,} ₽')

        doc.save(filename)
        messagebox.showinfo("Успех", f"Отчет сохранен:\n{os.path.basename(filename)}")

    def on_closing(self):
        self.root.destroy()