import json
from datetime import datetime

MANAGERS = ["Иванов А.", "Петров Б.", "Сидорова В.", "Козлов Г.", "Морозова Д."]
OPERATORS = ["МТС", "Билайн", "Мегафон", "Tele2"]
SERVICES = ["Мобильная связь", "Интернет", "ТВ"]
PAY_TYPES = ["Наличные", "Карта", "Перевод"]
STATUSES = ["Оплачено", "Неоплачено"]
PERIODS = ["В месяц", "В день"]

OP_MAP = {"МТС": "1", "Билайн": "2", "Мегафон": "3", "Tele2": "4"}
SRV_MAP = {"Мобильная связь": "v", "Интернет": "i", "ТВ": "t"}

# Конфигурация колонок для Treeview
TARIFF_COLUMNS = {
    "id": {"text": "ID", "width": 70, "anchor": "center", "minwidth": 50},
    "name": {"text": "Название", "width": 120, "anchor": "w", "minwidth": 80},
    "operator": {"text": "Оператор", "width": 100, "anchor": "w", "minwidth": 70},
    "service_type": {"text": "Услуга", "width": 120, "anchor": "w", "minwidth": 80},
    "gb": {"text": "ГБ", "width": 100, "anchor": "center", "minwidth": 70},
    "minutes": {"text": "Минуты", "width": 100, "anchor": "center", "minwidth": 70},
    "price": {"text": "Цена", "width": 120, "anchor": "e", "minwidth": 80},
    "action": {"text": "Действия", "width": 160, "anchor": "center", "minwidth": 120}
}

SALES_COLUMNS = {
    "id": {"text": "ID", "width": 100, "anchor": "center", "minwidth": 70},
    "tariff_name": {"text": "Тариф", "width": 120, "anchor": "w", "minwidth": 80},
    "operator": {"text": "Оператор", "width": 100, "anchor": "w", "minwidth": 70},
    "service_type": {"text": "Услуга", "width": 120, "anchor": "w", "minwidth": 80},
    "gb": {"text": "ГБ", "width": 60, "anchor": "center", "minwidth": 50},
    "minutes": {"text": "Мин", "width": 60, "anchor": "center", "minwidth": 50},
    "price": {"text": "Цена", "width": 70, "anchor": "e", "minwidth": 50},
    "quantity": {"text": "Кол-во", "width": 60, "anchor": "center", "minwidth": 50},
    "total_price": {"text": "Сумма", "width": 80, "anchor": "e", "minwidth": 60},
    "manager": {"text": "Менеджер", "width": 100, "anchor": "w", "minwidth": 70},
    "sale_date": {"text": "Дата", "width": 100, "anchor": "center", "minwidth": 70},
    "pay_type": {"text": "Оплата", "width": 100, "anchor": "w", "minwidth": 70},
    "status": {"text": "Статус", "width": 90, "anchor": "center", "minwidth": 70},
    "action": {"text": "Действия", "width": 200, "anchor": "center", "minwidth": 150}
}

COLORS = {
    "bg": "#2c2c2c",
    "bg_card": "#3a3a3a",
    "bg_input": "#4a4a4a",
    "fg": "#d4d4d4",
    "fg_light": "#f0f0f0",
    "white": "#ffffff",
    "gray": "#888888",
    "accent_green": "#00ff41",
    "danger_red": "#ff1744",
    "blue": "#3399ff",
    "orange": "#f29c0f",
    "header_bg": "#2c3e50",
    "button_active": "#2c3e50",
    "button_inactive": "#3a3a3a",
    "add_btn": "#27ae60",
    "delete_btn": "#e74c3c",
    "status_btn": "#f39c12",
    "tree_bg": "#1e1e1e",
}


def generate_tariff_id(operator, service):
    """Генерация ID тарифа"""
    op_code = OP_MAP.get(operator, "XX")
    srv_code = SRV_MAP.get(service, "X")
    return f"{op_code}{srv_code}"


def generate_sale_id():
    """Генерация ID продажи"""
    return f"ЧЕК-{int(datetime.now().timestamp())}"


def format_gb(value):
    return "Безлимит" if value == -1 else f"{value} ГБ"


def format_minutes(value):
    return "Безлимит" if value == -1 else f"{value} мин"


def format_price(value, period="В месяц"):
    period_text = "мес" if period == "В месяц" else "день"
    return f"{value} ₽/{period_text}"


def validate_number(value, default=0):
    try:
        return int(value) if value else default
    except ValueError:
        return default


def apply_filters(data, filters, mode):
    """
    Универсальная функция фильтрации данных
    """
    if not filters:
        return data

    result = data[:]

    # Поиск по названию
    if filters.get('search'):
        search = filters['search'].lower()
        if mode == "tariffs":
            result = [item for item in result if search in item.get('name', '').lower()]
        else:
            result = [item for item in result if search in item.get('tariff_name', '').lower()]

    # Фильтры для тарифов и продаж
    if filters.get('operator'):
        result = [item for item in result if item.get('operator') == filters['operator']]

    if filters.get('service_type'):
        result = [item for item in result if item.get('service_type') == filters['service_type']]

    if filters.get('period'):
        result = [item for item in result if item.get('period') == filters['period']]

    if filters.get('manager'):
        result = [item for item in result if item.get('manager') == filters['manager']]

    if filters.get('status'):
        result = [item for item in result if item.get('status') == filters['status']]

    if filters.get('pay_type'):
        result = [item for item in result if item.get('pay_type') == filters['pay_type']]

    # Числовые фильтры
    numeric_filters = [
        ('gb_from', 'gb', 'from'),
        ('gb_to', 'gb', 'to'),
        ('min_from', 'minutes', 'from'),
        ('min_to', 'minutes', 'to'),
        ('price_from', 'price', 'from'),
        ('price_to', 'price', 'to'),
        ('qty_from', 'quantity', 'from'),
        ('qty_to', 'quantity', 'to'),
        ('total_from', 'total_price', 'from'),
        ('total_to', 'total_price', 'to'),
    ]

    for filter_key, field, filter_type in numeric_filters:
        if filters.get(filter_key):
            try:
                val = int(filters[filter_key])
                if filter_type == 'from':
                    result = [item for item in result if item.get(field, 0) >= val]
                else:
                    result = [item for item in result if item.get(field, 0) <= val]
            except ValueError:
                pass

    # Фильтры по дате
    if filters.get('date_from'):
        result = [item for item in result if item.get('sale_date', '') >= filters['date_from']]

    if filters.get('date_to'):
        result = [item for item in result if item.get('sale_date', '') <= filters['date_to']]

    return result


def get_tariff_by_name(db_instance, name):
    """Получение тарифа по имени"""
    tariffs = db_instance.get_tariffs()
    for t in tariffs:
        if t.get('name') == name:
            return t
    return None


def init_test_data(db_instance):
    """Инициализация тестовых данных"""
    if not db_instance.get_tariffs():
        db_instance.add_tariff("Смарт", "МТС", "Мобильная связь", 10, 500, 350, "В месяц")
        db_instance.add_tariff("Безлимит", "Билайн", "Интернет", -1, -1, 590, "В месяц")
        db_instance.add_tariff("Старт", "Мегафон", "Мобильная связь", 5, 200, 200, "В месяц")
        db_instance.add_tariff("Домашний", "Tele2", "ТВ", 0, 0, 150, "В месяц")
        db_instance.add_tariff("Гига", "МТС", "Интернет", 30, 0, 450, "В месяц")

        managers = ["Иванов А.", "Петров Б.", "Сидорова В."]
        tariffs = db_instance.get_tariffs()
        for i in range(5):
            t = tariffs[i % len(tariffs)]
            db_instance.add_sale(
                t["name"], t["operator"], t["service_type"],
                t["gb"], t["minutes"], t["price"],
                i % 3 + 1,
                t["price"] * (i % 3 + 1),
                managers[i % len(managers)],
                datetime.now().strftime("%Y-%m-%d"),
                "Наличные" if i % 2 == 0 else "Карта",
                "Оплачено" if i % 3 != 0 else "Неоплачено"
            )