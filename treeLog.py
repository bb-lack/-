import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

from core import COLORS, format_gb, format_minutes, format_price, apply_filters, TARIFF_COLUMNS, SALES_COLUMNS
from db import db


def setup_columns(tree, columns):
    """Настройка колонок для Treeview"""
    tree['columns'] = list(columns.keys())
    for col_name, col_config in columns.items():
        tree.heading(col_name, text=col_config['text'])
        tree.column(col_name, width=col_config['width'], anchor=col_config['anchor'], minwidth=col_config['minwidth'])


class TreeHandler:
    def __init__(self, parent, mode="tariffs", update_status_callback=None):
        self.mode = mode
        self.update_status = update_status_callback
        self.current_filters = {}
        self.edit_frame = None

        self.frame = tk.Frame(parent, bg=COLORS['tree_bg'])
        self.frame.pack(fill=tk.BOTH, expand=True)
        self.frame.grid_rowconfigure(0, weight=1)
        self.frame.grid_columnconfigure(0, weight=1)

        self.canvas = tk.Canvas(self.frame, bg=COLORS['tree_bg'])
        self.canvas.grid(row=0, column=0, sticky="nsew")

        self.scroll_y = ttk.Scrollbar(self.frame, orient=tk.VERTICAL, command=self.canvas.yview)
        self.scroll_y.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=self.scroll_y.set)

        self.scroll_x = ttk.Scrollbar(self.frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.scroll_x.grid(row=1, column=0, sticky="ew")
        self.canvas.configure(xscrollcommand=self.scroll_x.set)

        self.tree_frame = tk.Frame(self.canvas, bg=COLORS['tree_bg'])
        self.canvas.create_window((0, 0), window=self.tree_frame, anchor="nw")

        self.tree = ttk.Treeview(self.tree_frame, show='headings')
        self.tree.pack(fill=tk.BOTH, expand=True)

        self.tree.bind("<Button-1>", self.on_click)

        def update_scrollregion(event):
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))

        def update_canvas_width(event):
            self.canvas.itemconfig(self.canvas.find_withtag("all")[0], width=event.width)
            self.canvas.configure(scrollregion=self.canvas.bbox("all"))

        self.tree_frame.bind("<Configure>", update_scrollregion)
        self.canvas.bind("<Configure>", update_canvas_width)
        self.frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

        self._bind_mousewheel()
        self.refresh()

    def _bind_mousewheel(self):
        def on_mousewheel(event):
            self.canvas.yview_scroll(-1 if (event.num == 4 or event.delta > 0) else 1, "units")

        def on_shift_mousewheel(event):
            self.canvas.xview_scroll(-1 if (event.num == 4 or event.delta > 0) else 1, "units")

        for e in ["<MouseWheel>", "<Button-4>", "<Button-5>"]:
            self.canvas.bind_all(e, on_mousewheel)
        for e in ["<Shift-MouseWheel>", "<Shift-Button-4>", "<Shift-Button-5>"]:
            self.canvas.bind_all(e, on_shift_mousewheel)

    def get_columns(self):
        """Возвращает конфигурацию колонок из core.py"""
        if self.mode == "tariffs":
            return TARIFF_COLUMNS
        else:
            return SALES_COLUMNS

    def get_data(self):
        return db.get_tariffs() if self.mode == "tariffs" else db.get_sales()

    def apply_filters(self, filters):
        self.current_filters = filters
        self.refresh()

    def refresh(self):
        self._destroy_edit_frame()
        for item in self.tree.get_children():
            self.tree.delete(item)

        setup_columns(self.tree, self.get_columns())
        data = self.get_data()
        filtered = apply_filters(data, self.current_filters, self.mode)

        if self.mode == "tariffs":
            for row in filtered:
                gb = format_gb(row.get('gb', 0))
                mn = format_minutes(row.get('minutes', 0))
                pr = format_price(row.get('price', 0), row.get('period', 'В месяц'))
                self.tree.insert("", "end", values=(
                    row.get("id", ""),
                    row.get("name", ""),
                    row.get("operator", ""),
                    row.get("service_type", ""),
                    gb,
                    mn,
                    pr,
                    "[ ред. ] [ удал. ]"
                ))
            self.tree.insert("", "end", values=("", "", "", "", "", "", "", "[ + ]"))
        else:
            for row in filtered:
                self.tree.insert("", "end", values=(
                    row.get("id", ""),
                    row.get("tariff_name", ""),
                    row.get("operator", ""),
                    row.get("service_type", ""),
                    row.get("gb", ""),
                    row.get("minutes", ""),
                    row.get("price", ""),
                    row.get("quantity", ""),
                    row.get("total_price", ""),
                    row.get("manager", ""),
                    row.get("sale_date", ""),
                    row.get("pay_type", ""),
                    row.get("status", ""),
                    "[ ред. ] [ стат. ] [ удал. ]"
                ))
            self.tree.insert("", "end", values=("", "", "", "", "", "", "", "", "", "", "", "", "", "[ + ]"))

        self.canvas.after(10, lambda: self.canvas.configure(scrollregion=self.canvas.bbox("all")))

    def _destroy_edit_frame(self):
        if self.edit_frame and self.edit_frame.winfo_exists():
            self.edit_frame.destroy()
            self.edit_frame = None

    def on_click(self, event):
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        item = self.tree.identify_row(event.y)
        if not item:
            return

        col = self.tree.identify_column(event.x)
        vals = self.tree.item(item, "values")
        if not vals:
            return

        col_idx = int(col.replace("#", "")) - 1
        columns = self.get_columns()
        col_name = list(columns.keys())[col_idx]

        if col_name != "action":
            return

        self._destroy_edit_frame()

        if self.mode == "tariffs":
            if vals[7] == "[ + ]":
                self._edit_tariff_form(item, False)
            else:
                widths = [self.tree.column(c, "width") for c in self.tree["columns"]]
                x_off = sum(widths[:col_idx])
                if (event.x - x_off) < widths[col_idx] / 2:
                    self._edit_tariff_form(item, True)
                else:
                    if messagebox.askyesno("Удаление", f"Удалить тариф '{vals[1]}'?"):
                        db.delete_tariff(vals[0])
                        self.refresh()
                        if self.update_status:
                            self.update_status(f"удален тариф {vals[1]}")
        else:
            if vals[13] == "[ + ]":
                self._edit_sale_form(item, False)
                return
            widths = [self.tree.column(c, "width") for c in self.tree["columns"]]
            x_off = sum(widths[:col_idx])
            click_x = event.x - x_off
            cell_w = widths[col_idx]
            if click_x < cell_w / 3:
                self._edit_sale_form(item, True)
            elif click_x < cell_w * 2 / 3:
                self._change_status(item)
            else:
                self._delete_sale(item)

    def _create_edit_frame(self, item, is_edit):
        bbox = self.tree.bbox(item)
        if not bbox:
            return None, None
        _, y, _, h = bbox
        widths = [self.tree.column(c, "width") for c in self.tree["columns"]]

        self.edit_frame = tk.Frame(self.tree_frame, bg="white")
        self.edit_frame.place(x=0, y=y, width=sum(widths), height=h)
        return self.edit_frame, widths

    def _edit_tariff_form(self, item, is_edit):
        edit_frame, widths = self._create_edit_frame(item, is_edit)
        if not edit_frame:
            return

        vals = list(self.tree.item(item, "values")) if is_edit else ["", "", "", "", "50", "100", "150", "В месяц"]
        if is_edit:
            for i in (4, 5):
                vals[i] = "-1" if "Безлимит" in str(vals[i]) else "".join(filter(str.isdigit, str(vals[i])))
            vals[6] = "".join(filter(str.isdigit, str(vals[6])))
            vals[7] = "В день" if "дн." in str(vals[6]) else "В месяц"

        widgets = {}
        x_pos = 0

        tk.Label(edit_frame, text=vals[0] if is_edit else "Авто", bg="white", anchor="center").place(
            x=x_pos, y=0, width=widths[0], height=30)
        x_pos += widths[0]

        name_entry = ttk.Entry(edit_frame)
        name_entry.place(x=x_pos, y=0, width=widths[1], height=30)
        name_entry.insert(0, vals[1])
        x_pos += widths[1]

        op_cb = ttk.Combobox(edit_frame, values=["МТС", "Билайн", "Мегафон", "Tele2"], state="readonly")
        op_cb.place(x=x_pos, y=0, width=widths[2], height=30)
        if vals[2] in op_cb["values"]:
            op_cb.set(vals[2])
        x_pos += widths[2]

        srv_cb = ttk.Combobox(edit_frame, values=["Мобильная связь", "Интернет", "ТВ"], state="readonly")
        srv_cb.place(x=x_pos, y=0, width=widths[3], height=30)
        if vals[3] in srv_cb["values"]:
            srv_cb.set(vals[3])
        x_pos += widths[3]

        def calc_price(*args):
            try:
                g = -1 if widgets["gb"]["entry"].get().lower() in ["бл", "безлимит"] else int(
                    widgets["gb"]["entry"].get() or 0)
                m = -1 if widgets["min"]["entry"].get().lower() in ["бл", "безлимит"] else int(
                    widgets["min"]["entry"].get() or 0)
                day = period_cb.get() == "В день"
                total = (30 if day else 150) + ((300 if g == -1 else g * 5) + (200 if m == -1 else m * 2)) // (
                    30 if day else 1)
                price_lbl.config(text=str(max(7, total) if day else total))
            except:
                pass

        def make_scale(xp, w, key, val):
            f = tk.Frame(edit_frame, bg="white")
            f.place(x=xp, y=0, width=w, height=30)
            f.columnconfigure(0, weight=1)
            s = ttk.Scale(f, from_=-1, to=1000)
            s.grid(row=0, column=0, sticky="ew", padx=(2, 4))
            s.set(int(val) if val else 0)
            e = tk.Entry(f, width=4)
            e.grid(row=0, column=1, padx=(0, 4))
            e.insert(0, "БЛ" if int(val) == -1 else str(val))
            widgets[key] = {"entry": e, "scale": s}
            s.config(command=lambda v: [e.delete(0, tk.END),
                                        e.insert(0, "БЛ" if f"{float(v):.0f}" == "-1" else f"{float(v):.0f}"),
                                        calc_price()])
            e.bind("<KeyRelease>", lambda ev: [s.set(-1 if e.get().lower() in ["бл", "безлимит"] else int(
                e.get() or 0)) if e.get().isdigit() or e.get().lower() in ["бл", "безлимит"] else None, calc_price()])

        make_scale(x_pos, widths[4], "gb", vals[4])
        x_pos += widths[4]
        make_scale(x_pos, widths[5], "min", vals[5])
        x_pos += widths[5]

        period_cb = ttk.Combobox(edit_frame, values=["В месяц", "В день"], state="readonly")
        period_cb.place(x=x_pos, y=0, width=widths[6] // 2, height=30)
        period_cb.set(vals[7])
        period_cb.bind("<<ComboboxSelected>>", calc_price)
        price_lbl = tk.Label(edit_frame, text=str(vals[6]), bg="white", anchor="e", padx=5)
        price_lbl.place(x=x_pos + widths[6] // 2, y=0, width=widths[6] // 2, height=30)
        x_pos += widths[6]

        def save():
            op, srv, name, per = op_cb.get(), srv_cb.get(), name_entry.get(), period_cb.get()
            if not all([op, srv, name]):
                return

            existing = db.get_tariffs()
            for row in existing:
                if row.get("name", "").lower() == name.lower() and row.get("id") != (vals[0] if is_edit else None):
                    if not is_edit and not messagebox.askyesno("Дубликат",
                                                               f"Тариф '{name}' уже существует\nСоздать дубликат?"):
                        return
                    break

            g = -1 if widgets["gb"]["entry"].get().lower() in ["бл", "безлимит"] else int(
                widgets["gb"]["entry"].get() or 0)
            m = -1 if widgets["min"]["entry"].get().lower() in ["бл", "безлимит"] else int(
                widgets["min"]["entry"].get() or 0)
            price = int(price_lbl.cget("text"))

            if is_edit:
                db.update_tariff(vals[0], name, op, srv, g, m, price, per)
                msg = f"изменен тариф {name}"
            else:
                db.add_tariff(name, op, srv, g, m, price, per)
                msg = f"добавлен тариф {name}"

            if self.update_status:
                self.update_status(msg)
            self._destroy_edit_frame()
            self.refresh()

        bw = widths[7] // 2
        tk.Button(edit_frame, text="OK", command=save, bg=COLORS['accent_green'], fg='white').place(x=x_pos, y=0, width=bw,
                                                                                                     height=30)
        tk.Button(edit_frame, text="✕", command=self._destroy_edit_frame, bg=COLORS['danger_red'], fg='white').place(
            x=x_pos + bw, y=0, width=bw, height=30)

    def _edit_sale_form(self, item, is_edit):
        edit_frame, widths = self._create_edit_frame(item, is_edit)
        if not edit_frame:
            return

        vals = list(self.tree.item(item, "values")) if is_edit else [""] * 13
        widgets = {}
        x_pos = 0

        tariffs = db.get_tariffs()
        tariff_names = [t.get("name") for t in tariffs]

        def on_tariff_select(*args):
            for t in tariffs:
                if t.get("name") == tariff_cb.get():
                    op_label.config(text=t.get("operator", ""))
                    srv_label.config(text=t.get("service_type", ""))
                    gb_entry.delete(0, tk.END)
                    gb_entry.insert(0, str(t.get("gb", 0)))
                    min_entry.delete(0, tk.END)
                    min_entry.insert(0, str(t.get("minutes", 0)))
                    price_entry.delete(0, tk.END)
                    price_entry.insert(0, str(t.get("price", 0)))
                    update_total()
                    break

        def update_total(*args):
            try:
                qty = int(qty_entry.get() or 0)
                pr = float(price_entry.get() or 0)
                total_label.config(text=str(int(qty * pr)))
            except:
                pass

        combobox_lists = {
            "manager": ["Иванов А.", "Петров Б.", "Сидорова В.", "Козлов Г.", "Морозова Д."],
            "pay_type": ["Наличные", "Карта", "Перевод"],
            "status": ["Оплачено", "Неоплачено"]
        }

        for idx, col in enumerate(self.tree["columns"]):
            if col == "action":
                break
            w = widths[idx]

            if col == "id":
                widget = tk.Label(edit_frame, text=vals[idx] if is_edit else "Авто", bg="white", anchor="center")
            elif col == "tariff_name":
                widget = ttk.Combobox(edit_frame, values=tariff_names, state="readonly")
                widget.bind("<<ComboboxSelected>>", on_tariff_select)
                if is_edit and vals[idx] in tariff_names:
                    widget.set(vals[idx])
            elif col in ["operator", "service_type"]:
                widget = tk.Label(edit_frame, text=vals[idx] if is_edit else "", bg="white", anchor="center")
            elif col in ["gb", "minutes", "price", "quantity", "sale_date"]:
                widget = ttk.Entry(edit_frame)
                if is_edit:
                    widget.insert(0, vals[idx])
                if col == "sale_date" and not is_edit:
                    widget.insert(0, datetime.now().strftime("%Y-%m-%d"))
                if col in ["gb", "price", "quantity"]:
                    widget.bind("<KeyRelease>", update_total)
            elif col == "total_price":
                widget = tk.Label(edit_frame, text=vals[idx] if is_edit else "0", bg="white", anchor="e", padx=5)
            elif col in combobox_lists:
                widget = ttk.Combobox(edit_frame, values=combobox_lists[col], state="readonly")
                if is_edit and vals[idx] in combobox_lists[col]:
                    widget.set(vals[idx])
            else:
                widget = tk.Label(edit_frame, text=str(vals[idx]) if is_edit else "", bg="white", anchor="center")

            widget.place(x=x_pos, y=0, width=w, height=30)
            widgets[idx] = widget
            x_pos += w

            if col == "tariff_name":
                tariff_cb = widget
            elif col == "operator":
                op_label = widget
            elif col == "service_type":
                srv_label = widget
            elif col == "gb":
                gb_entry = widget
            elif col == "minutes":
                min_entry = widget
            elif col == "price":
                price_entry = widget
            elif col == "quantity":
                qty_entry = widget
            elif col == "total_price":
                total_label = widget

        def save():
            tariff_name = widgets[1].get() if isinstance(widgets[1], ttk.Combobox) else widgets[1].cget("text")
            operator = widgets[2].cget("text") if isinstance(widgets[2], tk.Label) else widgets[2].get()
            service_type = widgets[3].cget("text") if isinstance(widgets[3], tk.Label) else widgets[3].get()

            try:
                gb = int(widgets[4].get() or 0)
                minutes = int(widgets[5].get() or 0)
                price = float(widgets[6].get() or 0)
                quantity = int(widgets[7].get() or 0)
                total_price = int(
                    widgets[8].cget("text") if isinstance(widgets[8], tk.Label) else widgets[8].get() or 0)
            except:
                messagebox.showerror("Ошибка", "Проверьте числовые значения")
                return

            manager = widgets[9].get() if isinstance(widgets[9], ttk.Combobox) else widgets[9].cget("text")
            sale_date = widgets[10].get() if isinstance(widgets[10], ttk.Entry) else widgets[10].cget("text")
            pay_type = widgets[11].get() if isinstance(widgets[11], ttk.Combobox) else widgets[11].cget("text")
            status = widgets[12].get() if isinstance(widgets[12], ttk.Combobox) else widgets[12].cget("text")

            if not all([tariff_name, manager, sale_date]):
                messagebox.showwarning("Ошибка", "Заполните все обязательные поля")
                return

            try:
                if is_edit:
                    sale_id = vals[0]
                    db.update_sale(sale_id, tariff_name, operator, service_type, gb, minutes,
                                   price, quantity, total_price, manager, sale_date, pay_type, status)
                    if self.update_status:
                        self.update_status(f"изменена сделка {sale_id}")
                else:
                    db.add_sale(tariff_name, operator, service_type, gb, minutes,
                                price, quantity, total_price, manager, sale_date, pay_type, status)
                    if self.update_status:
                        self.update_status("добавлена новая сделка")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось сохранить: {str(e)}")
                return

            self._destroy_edit_frame()
            self.refresh()

        bw = widths[-1] // 2
        x_pos = sum(widths[:-1])
        tk.Button(edit_frame, text="OK", command=save, bg=COLORS['accent_green'], fg='white').place(x=x_pos, y=0, width=bw,
                                                                                                     height=30)
        tk.Button(edit_frame, text="✕", command=self._destroy_edit_frame, bg=COLORS['danger_red'], fg='white').place(
            x=x_pos + bw, y=0, width=bw, height=30)

    def _change_status(self, item):
        vals = self.tree.item(item, "values")
        if not vals:
            return
        new_status = "Неоплачено" if vals[12] == "Оплачено" else "Оплачено"
        if messagebox.askyesno("Изменение статуса", f"Изменить статус сделки {vals[0]} на '{new_status}'?"):
            db.update_sale_status(vals[0], new_status)
            if self.update_status:
                self.update_status(f"статус сделки {vals[0]} изменен на {new_status}")
            self.refresh()

    def _delete_sale(self, item):
        vals = self.tree.item(item, "values")
        if not vals:
            return
        if messagebox.askyesno("Удаление", f"Удалить сделку {vals[0]}?"):
            db.delete_sale(vals[0])
            if self.update_status:
                self.update_status(f"удалена сделка {vals[0]}")
            self.refresh()