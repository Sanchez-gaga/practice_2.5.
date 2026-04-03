import sqlite3
from decimal import Decimal

DB_NAME = "drink_shop.db"

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                type TEXT CHECK(type IN ('alcohol', 'non_alcohol')) NOT NULL,
                strength REAL DEFAULT 0,
                unit TEXT NOT NULL,
                stock REAL NOT NULL DEFAULT 0,
                price_per_unit REAL NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cocktails (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                price REAL NOT NULL
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cocktail_ingredients (
                cocktail_id INTEGER,
                ingredient_id INTEGER,
                quantity REAL NOT NULL,
                FOREIGN KEY (cocktail_id) REFERENCES cocktails(id) ON DELETE CASCADE,
                FOREIGN KEY (ingredient_id) REFERENCES ingredients(id),
                PRIMARY KEY (cocktail_id, ingredient_id)
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                item_type TEXT CHECK(item_type IN ('cocktail', 'ingredient')),
                item_id INTEGER,
                quantity REAL,
                revenue REAL
            )
        """)
        conn.commit()

def add_ingredient(name, ing_type, strength, unit, price_per_unit, stock=0):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                INSERT INTO ingredients (name, type, strength, unit, stock, price_per_unit)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (name, ing_type, strength, unit, stock, price_per_unit))
            conn.commit()
            print(f"Ингредиент '{name}' добавлен.")
        except sqlite3.IntegrityError:
            print("Ингредиент с таким названием уже существует.")

def list_ingredients():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, type, strength, unit, stock, price_per_unit FROM ingredients")
        rows = cursor.fetchall()
        if not rows:
            print("Нет ингредиентов.")
            return
        print("\n=== Ингредиенты ===")
        for row in rows:
            print(f"ID: {row[0]} | {row[1]} ({row[2]}) | Крепость: {row[3]}% | Ед.: {row[4]} | Остаток: {row[5]} | Цена за ед.: {row[6]:.2f}")
        print()

def update_stock(ingredient_id, quantity_change):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("UPDATE ingredients SET stock = stock + ? WHERE id = ?", (quantity_change, ingredient_id))
        if cursor.rowcount == 0:
            print(f"Ингредиент с ID {ingredient_id} не найден.")
        else:
            conn.commit()
            print("Остаток обновлён.")

def calculate_cocktail_abv(cocktail_id):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT ci.quantity, i.strength, i.type
            FROM cocktail_ingredients ci
            JOIN ingredients i ON ci.ingredient_id = i.id
            WHERE ci.cocktail_id = ?
        """, (cocktail_id,))
        components = cursor.fetchall()
        if not components:
            return 0.0
        total_alcohol_volume = 0.0
        total_volume = 0.0
        for qty, strength, typ in components:
            total_volume += qty
            if typ == 'alcohol':
                total_alcohol_volume += qty * (strength / 100.0)
        if total_volume == 0:
            return 0.0
        abv = (total_alcohol_volume / total_volume) * 100
        return round(abv, 2)

def add_cocktail(name, price):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute("INSERT INTO cocktails (name, price) VALUES (?, ?)", (name, price))
            conn.commit()
            print(f"Коктейль '{name}' добавлен. ID = {cursor.lastrowid}")
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            print("Коктейль с таким названием уже существует.")
            return None

def add_ingredient_to_cocktail(cocktail_id, ingredient_id, quantity):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM cocktails WHERE id = ?", (cocktail_id,))
        if not cursor.fetchone():
            print("Коктейль не найден.")
            return
        cursor.execute("SELECT id FROM ingredients WHERE id = ?", (ingredient_id,))
        if not cursor.fetchone():
            print("Ингредиент не найден.")
            return
        try:
            cursor.execute("""
                INSERT INTO cocktail_ingredients (cocktail_id, ingredient_id, quantity)
                VALUES (?, ?, ?)
            """, (cocktail_id, ingredient_id, quantity))
            conn.commit()
            print("Ингредиент добавлен в коктейль.")
        except sqlite3.IntegrityError:

            cursor.execute("""
                UPDATE cocktail_ingredients SET quantity = quantity + ?
                WHERE cocktail_id = ? AND ingredient_id = ?
            """, (quantity, cocktail_id, ingredient_id))
            conn.commit()
            print("Количество ингредиента обновлено.")

def list_cocktails():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, name, price FROM cocktails")
        cocktails = cursor.fetchall()
        if not cocktails:
            print("Нет коктейлей.")
            return
        print("\n=== Коктейли ===")
        for cid, name, price in cocktails:
            abv = calculate_cocktail_abv(cid)
            print(f"ID: {cid} | {name} | Крепость: {abv}% | Цена: {price:.2f}")
        print()

def show_cocktail_details(cocktail_id):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name, price FROM cocktails WHERE id = ?", (cocktail_id,))
        row = cursor.fetchone()
        if not row:
            print("Коктейль не найден.")
            return
        name, price = row
        abv = calculate_cocktail_abv(cocktail_id)
        print(f"\n=== Коктейль: {name} ===")
        print(f"Цена: {price:.2f}")
        print(f"Крепость: {abv}%")
        print("Состав:")
        cursor.execute("""
            SELECT i.name, ci.quantity, i.unit
            FROM cocktail_ingredientsci
            JOIN ingredients i ON ci.ingredient_id = i.id
            WHERE ci.cocktail_id = ?
        """, (cocktail_id,))
        comps = cursor.fetchall()
        for ing_name, qty, unit in comps:
            print(f"  - {ing_name}: {qty} {unit}")
        print()

def sell_cocktail(cocktail_id, quantity=1):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()

        cursor.execute("SELECT price FROM cocktails WHERE id = ?", (cocktail_id,))
        row = cursor.fetchone()
        if not row:
            print("Коктейль не найден.")
            return
        price = row[0]

        cursor.execute("SELECT ingredient_id, quantity FROM cocktail_ingredients WHERE cocktail_id = ?", (cocktail_id,))
        components = cursor.fetchall()
        if not components:
            print("Коктейль не имеет состава, продажа невозможна.")
            return

        insufficient = []
        for ing_id, req_qty in components:
            cursor.execute("SELECT stock FROM ingredients WHERE id = ?", (ing_id,))
            stock = cursor.fetchone()[0]
            if stock < req_qty * quantity:
                insufficient.append(ing_id)
        if insufficient:
            print("Недостаточно ингредиентов для продажи. Пополните склад.")
            return

        for ing_id, req_qty in components:
            cursor.execute("UPDATE ingredients SET stock = stock - ? WHERE id = ?", (req_qty * quantity, ing_id))

        revenue = price * quantity
        cursor.execute("""
            INSERT INTO sales (item_type, item_id, quantity, revenue)
            VALUES ('cocktail', ?, ?, ?)
        """, (cocktail_id, quantity, revenue))
        conn.commit()
        print(f"Продан коктейль в количестве {quantity}. Выручка: {revenue:.2f}")

def sell_ingredient(ingredient_id, quantity):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name, stock, price_per_unit FROM ingredients WHERE id = ?", (ingredient_id,))
        row = cursor.fetchone()
        if not row:
            print("Ингредиент не найден.")
            return
        name, stock, price = row
        if stock < quantity:
            print(f"Недостаточно {name} на складе. Доступно: {stock}")
            return
        new_stock = stock - quantity
        cursor.execute("UPDATE ingredients SET stock = ? WHERE id = ?", (new_stock, ingredient_id))
        revenue = price * quantity
        cursor.execute("""
            INSERT INTO sales (item_type, item_id, quantity, revenue)
            VALUES ('ingredient', ?, ?, ?)
        """, (ingredient_id, quantity, revenue))
        conn.commit()
        print(f"Продан {name} в количестве {quantity}. Выручка: {revenue:.2f}")


def restock_ingredient(ingredient_id, quantity):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM ingredients WHERE id = ?", (ingredient_id,))
        row = cursor.fetchone()
        if not row:
            print("Ингредиент не найден.")
            return
        cursor.execute("UPDATE ingredients SET stock = stock + ? WHERE id = ?", (quantity, ingredient_id))
        conn.commit()
        print(f"Склад пополнен: {row[0]} +{quantity}")

def main_menu():
    init_db()
    while True:
        print("\n=== I LOVE DRINK ===")
        print("1. Управление ингредиентами (добавить, список, пополнить)")
        print("2. Управление коктейлями (добавить, добавить состав, список, детали)")
        print("3. Продажа")
        print("4. Пополнение склада")
        print("5. Просмотр остатков")
        print("0. Выход")
        choice = input("Выберите действие: ").strip()
        if choice == '1':
            sub_menu_ingredients()
        elif choice == '2':
            sub_menu_cocktails()
        elif choice == '3':
            sell_menu()
        elif choice == '4':
            restock_menu()
        elif choice == '5':
            list_ingredients()
        elif choice == '0':
            print("До свидания!")
            break
        else:
            print("Неверный ввод.")

def sub_menu_ingredients():
    while True:
        print("\n--- Ингредиенты ---")
        print("1. Добавить ингредиент")
        print("2. Список всех ингредиентов")
        print("3. Вернуться в главное меню")
        ch = input("Выбор: ")
        if ch == '1':
            name = input("Название: ").strip()
            typ = input("Тип (alcohol/non_alcohol): ").strip().lower()
            if typ not in ('alcohol', 'non_alcohol'):
                print("Тип должен быть alcohol или non_alcohol")
                continue
            strength = 0.0
            if typ == 'alcohol':
                strength = float(input("Крепость (%): "))
            unit = input("Единица измерения (мл, шт, л): ").strip()
            price = float(input("Цена за единицу: "))
            stock = float(input("Начальный остаток: "))
            add_ingredient(name, typ, strength, unit, price, stock)
        elif ch == '2':
            list_ingredients()
        elif ch == '3':
            break
        else:
            print("Неверный ввод.")

def sub_menu_cocktails():
    while True:
        print("\n--- Коктейли ---")
        print("1. Добавить новый коктейль")
        print("2. Добавить ингредиент в коктейль")
        print("3. Список всех коктейлей")
        print("4. Показать детали коктейля")
        print("5. Вернуться в главное меню")
        ch = input("Выбор: ")
        if ch == '1':
            name = input("Название коктейля: ").strip()
            price = float(input("Цена продажи: "))
            add_cocktail(name, price)
        elif ch == '2':
            list_cocktails()
            cid = int(input("ID коктейля: "))
            list_ingredients()
            iid = int(input("ID ингредиента: "))
            qty = float(input("Количество (в единицах ингредиента): "))
            add_ingredient_to_cocktail(cid, iid, qty)
        elif ch == '3':
            list_cocktails()
        elif ch == '4':
            list_cocktails()
            cid = int(input("ID коктейля: "))
            show_cocktail_details(cid)
        elif ch == '5':
            break
        else:
            print("Неверный ввод.")

def sell_menu():
    print("\n--- Продажа ---")
    print("1. Продать коктейль")
    print("2. Продать напиток (ингредиент)")
    choice = input("Выбор: ")
    if choice == '1':
        list_cocktails()
        cid = int(input("ID коктейля: "))
        qty = int(input("Количество: "))
        sell_cocktail(cid, qty)
    elif choice == '2':
        list_ingredients()
        iid = int(input("ID ингредиента: "))
        qty = float(input("Количество: "))
        sell_ingredient(iid, qty)
    else:
        print("Неверный выбор.")

def restock_menu():
    print("\n Пополнение склада ")
    list_ingredients()
    iid = int(input("ID ингридиента: "))
    qty = float(input("Кол-во. для добавления: "))
    restock_ingredient(iid, qty)
if __name__ == "__main__":
    main_menu()