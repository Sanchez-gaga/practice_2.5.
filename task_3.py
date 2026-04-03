import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
import urllib.request
import json
import threading

DB_NAME = "currency_groups.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS group_currencies (
                group_id INTEGER,
                currency_code TEXT NOT NULL,
                FOREIGN KEY (group_id) REFERENCES groups(id) ON DELETE CASCADE,
                PRIMARY KEY (group_id, currency_code)
            )
        """)
        conn.commit()

def get_all_groups():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM groups ORDER BY name")
        return cursor.fetchall()

def create_group(name):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO groups (name) VALUES (?)", (name,))
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            return None

def delete_group(group_id):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM groups WHERE id = ?", (group_id,))
        conn.commit()
        return cursor.rowcount > 0

def get_group_currencies(group_id):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT currency_code FROM group_currencies WHERE group_id = ?", (group_id,))
        return [row[0] for row in cursor.fetchall()]

def add_currency_to_group(group_id, currency_code):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO group_currencies (group_id, currency_code) VALUES (?, ?)",
                           (group_id, currency_code.upper()))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

def remove_currency_from_group(group_id, currency_code):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM group_currencies WHERE group_id = ? AND currency_code = ?",
                       (group_id, currency_code.upper()))
        conn.commit()
        return cursor.rowcount > 0

def rename_group(group_id, new_name):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE groups SET name = ? WHERE id = ?", (new_name, group_id))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

CBR_URL = "https://www.cbr-xml-daily.ru/daily_json.js"

def fetch_rates():
    try:
        req = urllib.request.Request(CBR_URL, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read().decode('utf-8'))
            return data['Valute']
    except Exception as e:
        return None

class CurrencyApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Курсы валют (ЦБ РФ) с группами")
        self.root.geometry("700x600")
        self.rates = None
        init_db()

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.tab_all = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_all, text="Все курсы")
        self.setup_all_tab()

        self.tab_groups = ttk.Frame(self.notebook)
        self.notebook.add(self.tab_groups, text="Группы")
        self.setup_groups_tab()

        self.refresh_rates()

    def setup_all_tab(self):
        top_frame = ttk.Frame(self.tab_all)
        top_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Button(top_frame, text="Обновить курсы", command=self.refresh_rates).pack(side=tk.LEFT, padx=5)
        ttk.Label(top_frame, text="Код валюты:").pack(side=tk.LEFT, padx=(20,5))
        self.code_entry = ttk.Entry(top_frame, width=10)
        self.code_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(top_frame, text="Показать курс", command=self.show_single_rate).pack(side=tk.LEFT)

        self.rates_text = tk.Text(self.tab_all, wrap=tk.WORD, font=("Courier", 10))
        scroll = ttk.Scrollbar(self.tab_all, command=self.rates_text.yview)
        self.rates_text.configure(yscrollcommand=scroll.set)
        self.rates_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scroll.pack(side=tk.RIGHT, fill=tk.Y, pady=10)

    def refresh_rates(self):
        self.rates_text.delete(1.0, tk.END)
        self.rates_text.insert(tk.END, "Загрузка курсов...\n")
        threading.Thread(target=self._fetch_rates_thread, daemon=True).start()

    def _fetch_rates_thread(self):
        rates = fetch_rates()
        self.root.after(0, self._update_rates_display, rates)

    def _update_rates_display(self, rates):
        self.rates_text.delete(1.0, tk.END)
        if not rates:
            self.rates_text.insert(tk.END, "Не удалось загрузить курсы. Проверьте интернет.")
            return
        self.rates = rates
        self.rates_text.insert(tk.END, "=== КУРСЫ ВАЛЮТ (за 1 единицу) ===\n\n")
        for code, info in sorted(rates.items()):
            line = f"{code} ({info['Name']}): {info['Value']:.4f} руб.\n"
            self.rates_text.insert(tk.END, line)

    def show_single_rate(self):
        if not self.rates:
            messagebox.showerror("Ошибка", "Сначала обновите курсы.")
            return
        code = self.code_entry.get().strip().upper()
        if not code:
            messagebox.showwarning("Внимание", "Введите код валюты")
            return
        if code in self.rates:
            info = self.rates[code]
            msg = f"{code} ({info['Name']}): {info['Value']:.4f} руб."
        else:
            msg = f"Валюта {code} не найдена."
        messagebox.showinfo("Курс валюты", msg)

    def setup_groups_tab(self):
        left_frame = ttk.Frame(self.tab_groups)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        ttk.Label(left_frame, text="Список групп", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.group_listbox = tk.Listbox(left_frame, height=15)
        self.group_listbox.pack(fill=tk.BOTH, expand=True, pady=5)
        self.group_listbox.bind('«ListboxSelect»', self.on_group_select)

        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill=tk.X, pady=5)
        ttk.Button(btn_frame, text="Создать группу", command=self.create_group_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Переименовать", command=self.rename_group_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(btn_frame, text="Удалить группу", command=self.delete_group_dialog).pack(side=tk.LEFT, padx=2)

        right_frame = ttk.Frame(self.tab_groups)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5, pady=5)

        ttk.Label(right_frame, text="Валюты в группе", font=("Arial", 10, "bold")).pack(anchor=tk.W)
        self.currencies_listbox = tk.Listbox(right_frame, height=15)
        self.currencies_listbox.pack(fill=tk.BOTH, expand=True, pady=5)

        edit_frame = ttk.Frame(right_frame)
        edit_frame.pack(fill=tk.X, pady=5)
        ttk.Button(edit_frame, text="Добавить валюту", command=self.add_currency_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(edit_frame, text="Удалить валюту", command=self.remove_currency_dialog).pack(side=tk.LEFT, padx=2)
        ttk.Button(edit_frame, text="Показать курсы группы", command=self.show_group_rates).pack(side=tk.LEFT, padx=2)

        self.selected_group_id = None
        self.refresh_group_list()

    def refresh_group_list(self):
        self.group_listbox.delete(0, tk.END)
        groups = get_all_groups()
        self.group_ids = {}
        for gid, name in groups:
            self.group_listbox.insert(tk.END, name)
            self.group_ids[name] = gid
        if groups:
            self.group_listbox.selection_set(0)
            self.on_group_select()

    def on_group_select(self, event=None):
        selection = self.group_listbox.curselection()
        if not selection:
            self.currencies_listbox.delete(0, tk.END)
            self.selected_group_id = None
            return
        group_name = self.group_listbox.get(selection[0])
        self.selected_group_id = self.group_ids.get(group_name)
        if self.selected_group_id:
            currencies = get_group_currencies(self.selected_group_id)
            self.currencies_listbox.delete(0, tk.END)
            for curr in sorted(currencies):
                self.currencies_listbox.insert(tk.END, curr)

    def create_group_dialog(self):
        name = simpledialog.askstring("Новая группа", "Введите название группы:")
        if name and name.strip():
            gid = create_group(name.strip())
            if gid:
                self.refresh_group_list()
                messagebox.showinfo("Успех", f"Группа '{name}' создана.")
            else:
                messagebox.showerror("Ошибка", "Группа с таким названием уже существует.")
        else:
            messagebox.showwarning("Внимание", "Название не может быть пустым.")

    def rename_group_dialog(self):
        if not self.selected_group_id:
            messagebox.showwarning("Внимание", "Выберите группу.")
            return
        old_name = self.group_listbox.get(self.group_listbox.curselection()[0])
        new_name = simpledialog.askstring("Переименовать", f"Новое название для '{old_name}':", initialvalue=old_name)
        if new_name and new_name.strip():
            if rename_group(self.selected_group_id, new_name.strip()):
                self.refresh_group_list()
                messagebox.showinfo("Успех", f"Группа переименована в '{new_name}'.")
            else:
                messagebox.showerror("Ошибка", "Группа с таким именем уже существует.")
        else:
            messagebox.showwarning("Внимание", "Название не может быть пустым.")

    def delete_group_dialog(self):
        if not self.selected_group_id:
            messagebox.showwarning("Внимание", "Выберите группу.")
            return
        name = self.group_listbox.get(self.group_listbox.curselection()[0])
        if messagebox.askyesno("Удаление", f"Удалить группу '{name}'? Все валюты внутри также будут удалены."):
            delete_group(self.selected_group_id)
            self.refresh_group_list()
            messagebox.showinfo("Успех", "Группа удалена.")

    def add_currency_dialog(self):
        if not self.selected_group_id:
            messagebox.showwarning("Внимание", "Выберите группу.")
            return
        code =simpledialog.askstring("Добавить валюту", "Введите код валюты (например, USD, EUR):")
        if code:
            code = code.strip().upper()
            if not code:
                return
            if self.rates and code not in self.rates:
                if not messagebox.askyesno("Неизвестный код", f"Валюта {code} не найдена в текущих курсах. Всё равно добавить?"):
                    return
            if add_currency_to_group(self.selected_group_id, code):
                self.on_group_select()
                messagebox.showinfo("Успех", f"Валюта {code} добавлена.")
            else:
                messagebox.showerror("Ошибка", f"Валюта {code} уже есть в этой группе.")

    def remove_currency_dialog(self):
        if not self.selected_group_id:
            messagebox.showwarning("Внимание", "Выберите группу.")
            return
        selection = self.currencies_listbox.curselection()
        if not selection:
            messagebox.showwarning("Внимание", "Выберите валюту для удаления.")
            return
        code = self.currencies_listbox.get(selection[0])
        if messagebox.askyesno("Удалить", f"Удалить валюту {code} из группы?"):
            remove_currency_from_group(self.selected_group_id, code)
            self.on_group_select()
            messagebox.showinfo("Успех", "Валюта удалена.")

    def show_group_rates(self):
        if not self.selected_group_id:
            messagebox.showwarning("Внимание", "Выберите группу.")
            return
        if not self.rates:
            if not messagebox.askyesno("Нет курсов", "Курсы ещё не загружены. Загрузить сейчас?"):
                return
            self.refresh_rates()
            self.root.after(1000, lambda: self._show_group_rates_after())
        else:
            self._show_group_rates_now()

    def _show_group_rates_after(self):
        if self.rates:
            self._show_group_rates_now()
        else:
            messagebox.showerror("Ошибка", "Не удалось загрузить курсы. Попробуйте позже.")

    def _show_group_rates_now(self):
        currencies = get_group_currencies(self.selected_group_id)
        if not currencies:
            messagebox.showinfo("Группа пуста", "В этой группе нет валют.")
            return
        group_name = self.group_listbox.get(self.group_listbox.curselection()[0])
        text = f"Курсы валют группы '{group_name}':\n\n"
        for code in sorted(currencies):
            if code in self.rates:
                info = self.rates[code]
                text += f"{code} ({info['Name']}): {info['Value']:.4f} руб.\n"
            else:
                text += f"{code}: не найдена в текущих курсах\n"
        messagebox.showinfo("Курсы группы", text)

if __name__ == "__main__":
    root = tk.Tk()
    app = CurrencyApp(root)
    root.mainloop()