import tkinter as tk
from uiDesktop import DesktopUI
from db import db
from core import init_test_data

if __name__ == "__main__":
    print("Запуск десктопной версии...")
    init_test_data(db)
    root = tk.Tk()
    app = DesktopUI(root)
    root.mainloop()