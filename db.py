# db.py
import os
import json
import requests
from datetime import datetime
from core import generate_tariff_id, generate_sale_id

GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GITHUB_REPO = os.environ.get("GITHUB_REPO", "")
GITHUB_PATH = "data.json"


class DB:
    def __init__(self):
        self.data = {"tariffs": [], "sales": []}
        self.sha = None
        self.use_github = bool(GITHUB_TOKEN and GITHUB_REPO)
        if self.use_github:
            self.load_from_github()
        else:
            self.load_from_local()

    def _github_headers(self):
        return {
            "Authorization": f"token {GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json"
        }

    def load_from_github(self):
        try:
            url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{GITHUB_PATH}"
            response = requests.get(url, headers=self._github_headers())
            if response.status_code == 200:
                content = response.json()
                import base64
                decoded = base64.b64decode(content["content"]).decode("utf-8")
                self.data = json.loads(decoded)
                self.sha = content["sha"]
            else:
                self.data = {"tariffs": [], "sales": []}
                self.save_to_github()
        except Exception as e:
            print(f"Ошибка загрузки из GitHub: {e}")
            self.data = {"tariffs": [], "sales": []}

    def save_to_github(self):
        if not self.use_github:
            return self.save_to_local()
        try:
            import base64
            content = json.dumps(self.data, ensure_ascii=False, indent=2)
            encoded = base64.b64encode(content.encode("utf-8")).decode("utf-8")
            url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{GITHUB_PATH}"
            response = requests.get(url, headers=self._github_headers())
            payload = {
                "message": f"Update data {datetime.now().strftime('%Y-%m-%d %H:%M')}",
                "content": encoded,
                "branch": "main"
            }
            if response.status_code == 200:
                payload["sha"] = response.json()["sha"]
            response = requests.put(url, headers=self._github_headers(), json=payload)
            if response.status_code not in [200, 201]:
                print(f"Ошибка сохранения: {response.status_code}")
        except Exception as e:
            print(f"Ошибка сохранения в GitHub: {e}")

    def load_from_local(self):
        try:
            with open("data.json", "r", encoding="utf-8") as f:
                self.data = json.load(f)
        except:
            self.data = {"tariffs": [], "sales": []}
            self.save_to_local()

    def save_to_local(self):
        with open("data.json", "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def _save(self):
        if self.use_github:
            self.save_to_github()
        else:
            self.save_to_local()

    def get_tariffs(self):
        return self.data.get("tariffs", [])

    def add_tariff(self, name, operator, service, gb, minutes, price, period):
        tariff_id = generate_tariff_id(operator, service)
        tariff = {
            "id": tariff_id,
            "name": name,
            "operator": operator,
            "service_type": service,
            "gb": gb,
            "minutes": minutes,
            "price": price,
            "period": period
        }
        self.data["tariffs"].append(tariff)
        self._save()
        return tariff_id

    def update_tariff(self, tariff_id, name, operator, service, gb, minutes, price, period):
        for t in self.data["tariffs"]:
            if t["id"] == tariff_id:
                t.update({
                    "name": name,
                    "operator": operator,
                    "service_type": service,
                    "gb": gb,
                    "minutes": minutes,
                    "price": price,
                    "period": period
                })
                self._save()
                return True
        return False

    def delete_tariff(self, tariff_id):
        """Удаляет тариф по ID"""
        self.data["tariffs"] = [t for t in self.data["tariffs"] if t.get("id") != tariff_id]
        self._save()

    def get_sales(self, limit=1000):
        sales = self.data.get("sales", [])
        return sorted(sales, key=lambda x: x.get("sale_date", ""), reverse=True)[:limit]

    def add_sale(self, tariff_name, operator, service_type, gb, minutes, price,
                 quantity, total_price, manager, sale_date, pay_type, status):
        sale_id = generate_sale_id()
        sale = {
            "id": sale_id,
            "tariff_name": tariff_name,
            "operator": operator,
            "service_type": service_type,
            "gb": gb,
            "minutes": minutes,
            "price": price,
            "quantity": quantity,
            "total_price": total_price,
            "manager": manager,
            "sale_date": sale_date,
            "pay_type": pay_type,
            "status": status
        }
        self.data["sales"].append(sale)
        self._save()
        return sale_id

    def update_sale(self, sale_id, tariff_name, operator, service_type, gb, minutes,
                    price, quantity, total_price, manager, sale_date, pay_type, status):
        for s in self.data["sales"]:
            if s["id"] == sale_id:
                s.update({
                    "tariff_name": tariff_name,
                    "operator": operator,
                    "service_type": service_type,
                    "gb": gb,
                    "minutes": minutes,
                    "price": price,
                    "quantity": quantity,
                    "total_price": total_price,
                    "manager": manager,
                    "sale_date": sale_date,
                    "pay_type": pay_type,
                    "status": status
                })
                self._save()
                return True
        return False

    def update_sale_status(self, sale_id, new_status):
        """Обновляет статус продажи по ID"""
        for s in self.data["sales"]:
            if s["id"] == sale_id:
                s["status"] = new_status
                self._save()
                return True
        return False

    def delete_sale(self, sale_id):
        """Удаляет продажу по ID (исправлено!)"""
        # Фильтруем список, оставляя только те продажи, у которых ID не совпадает
        self.data["sales"] = [s for s in self.data["sales"] if s.get("id") != sale_id]
        self._save()

    def clear_all_sales(self):
        self.data["sales"] = []
        self._save()


db = DB()