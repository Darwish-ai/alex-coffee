import csv
import sqlite3
from datetime import datetime

DB = "alexcoffee.db"
VAT = 0.14
MENU = [("Latte", 45, "Hot"), ("Espresso", 35, "Hot"), ("Tea", 20, "Hot"),
        ("Iced Mocha", 60, "Cold"), ("Croissant", 30, "Bakery")]


# ----------------------------------------------------------------------
# Connection and setup  (Practice 1)
# ----------------------------------------------------------------------
def connect():
    """Open a connection with foreign-key checking switched ON.

    SQLite ignores FOREIGN KEY rules unless this PRAGMA is set,
    and it must be set on every new connection.
    """
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def setup():
    """Create the three tables (if missing) and load the menu once."""
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
            price REAL NOT NULL, category TEXT)""")
        con.execute("""CREATE TABLE IF NOT EXISTS orders(
            id INTEGER PRIMARY KEY, created_at TEXT NOT NULL,
            payment TEXT NOT NULL, total REAL NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS order_items(
            id INTEGER PRIMARY KEY,
            order_id   INTEGER NOT NULL REFERENCES orders(id),
            product_id INTEGER NOT NULL REFERENCES products(id),
            qty INTEGER NOT NULL, price REAL NOT NULL)""")
        # seed the menu only when the products table is empty
        if con.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            con.executemany(
                "INSERT INTO products(name, price, category) VALUES (?, ?, ?)",
                MENU)


def list_products():
    """Return [(id, name, price), ...] sorted by category, then name."""
    with connect() as con:
        return con.execute(
            "SELECT id, name, price FROM products ORDER BY category, name"
        ).fetchall()


def add_product(name, price, category):          # Practice 1 stretch
    """Add a menu item. Returns False if the name already exists."""
    try:
        with connect() as con:
            con.execute(
                "INSERT INTO products(name, price, category) VALUES (?, ?, ?)",
                (name, price, category))
        return True
    except sqlite3.IntegrityError:
        return False


# ----------------------------------------------------------------------
# Saving a receipt  (Practice 2)
# ----------------------------------------------------------------------
def save_order(cart, payment):
    """Save one receipt: header + all its lines in ONE transaction.

    cart    : list of (product_id, qty, price)
    returns : (order_id, total)
    Either everything is saved, or nothing is (rollback on any error).
    """
    if not cart:
        raise ValueError("The cart is empty")
    subtotal = sum(qty * price for _, qty, price in cart)
    total = round(subtotal * (1 + VAT), 2)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    with connect() as con:                       # one transaction
        cur = con.execute(
            "INSERT INTO orders(created_at, payment, total) VALUES (?, ?, ?)",
            (now, payment, total))
        order_id = cur.lastrowid
        con.executemany(
            "INSERT INTO order_items(order_id, product_id, qty, price) "
            "VALUES (?, ?, ?, ?)",
            [(order_id, pid, qty, price) for pid, qty, price in cart])
    return order_id, total


def order_details(order_id):                     # Practice 2 stretch
    """Return [(name, qty, line_total), ...] for one receipt."""
    with connect() as con:
        return con.execute("""
            SELECT p.name, i.qty, i.qty * i.price
            FROM order_items AS i JOIN products AS p ON p.id = i.product_id
            WHERE i.order_id = ?""", (order_id,)).fetchall()


# ----------------------------------------------------------------------
# Orders list and reports  (Practice 3)
# ----------------------------------------------------------------------
def todays_orders():
    """Return [(id, time, payment, total), ...] for today, newest first."""
    today = datetime.now().strftime("%Y-%m-%d")
    with connect() as con:
        return con.execute(
            "SELECT id, substr(created_at, 12), payment, total FROM orders "
            "WHERE created_at LIKE ? ORDER BY id DESC",
            (today + "%",)).fetchall()


def sales_by_product():
    """Return [(name, qty, sales), ...] with the best seller first."""
    with connect() as con:
        return con.execute("""
            SELECT p.name, SUM(i.qty), SUM(i.qty * i.price)
            FROM order_items AS i
            JOIN products AS p ON p.id = i.product_id
            GROUP BY p.name
            ORDER BY SUM(i.qty * i.price) DESC""").fetchall()


def export_report(path="report.csv"):            # Practice 3 stretch
    """Write the sales report to a CSV file and return the row count."""
    rows = sales_by_product()
    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows([("product", "qty", "sales_egp")] + rows)
    return len(rows)


if __name__ == "__main__":
    setup()
    print(list_products())