"""app.py - the screen layer of Alex Coffee Desktop.

Rule: this file never writes SQL. It only calls functions from db.py.
"""
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox

import db

# ----------------------------------------------------------------------
# Start-up: create the database, load the menu from it
# ----------------------------------------------------------------------
db.setup()
products = {name: (pid, price) for pid, name, price in db.list_products()}
cart = []                      # list of (product_id, name, qty, price)

root = tk.Tk()
root.title("Alex Coffee Desktop")

left = ttk.Frame(root, padding=10)
left.grid(row=0, column=0, sticky="n")
right = ttk.Frame(root, padding=10)
right.grid(row=0, column=1, sticky="n")

item_var = tk.StringVar(value=list(products)[0])
qty_var = tk.IntVar(value=1)
pay_var = tk.StringVar(value="Cash")


# ----------------------------------------------------------------------
# Cart (lives in memory only - no SQL until the cashier presses Pay)
# ----------------------------------------------------------------------
def show_cart():
    """Redraw the cart table and the total (including VAT)."""
    cart_tree.delete(*cart_tree.get_children())
    subtotal = 0
    for pid, name, qty, price in cart:
        line = qty * price
        subtotal += line
        cart_tree.insert("", "end", values=(name, qty, f"{line:.2f}"))
    total_lbl.config(text=f"Total: {subtotal * (1 + db.VAT):.2f} EGP")


def add_item():
    try:
        qty = qty_var.get()                  # raises TclError if not a number
    except tk.TclError:
        messagebox.showerror("Quantity", "Type a whole number")
        return
    if not 1 <= qty <= 20:
        messagebox.showerror("Quantity", "Quantity must be 1 to 20")
        return
    name = item_var.get()
    pid, price = products[name]
    cart.append((pid, name, qty, price))
    show_cart()


def remove_item():                           # Bonus 1
    selected = cart_tree.selection()
    if not selected:
        return
    cart.pop(cart_tree.index(selected[0]))
    show_cart()


# ----------------------------------------------------------------------
# Paying and today's orders
# ----------------------------------------------------------------------
def show_orders():
    orders_tree.delete(*orders_tree.get_children())
    for row in db.todays_orders():
        orders_tree.insert("", "end", values=row)


def pay():
    if not cart:
        messagebox.showwarning("Empty cart", "Add something first")
        return
    lines = [(pid, qty, price) for pid, _, qty, price in cart]
    try:
        order_id, total = db.save_order(lines, pay_var.get())
    except sqlite3.Error as e:               # any database problem
        messagebox.showerror("Database error", f"Order not saved: {e}")
        return                               # keep the cart: customer is waiting
    messagebox.showinfo("Paid", f"Order #{order_id} saved · {total:.2f} EGP")
    cart.clear()
    show_cart()
    show_orders()                            # the screen now matches the database


# ----------------------------------------------------------------------
# Sales report window
# ----------------------------------------------------------------------
def open_report():
    win = tk.Toplevel(root)
    win.title("Sales by product")
    tree = ttk.Treeview(win, columns=("p", "q", "s"), show="headings", height=8)
    for col, text in [("p", "Product"), ("q", "Qty"), ("s", "Sales EGP")]:
        tree.heading(col, text=text)
    tree.column("p", width=160)
    tree.column("q", width=60, anchor="e")
    tree.column("s", width=100, anchor="e")
    for name, qty, sales in db.sales_by_product():
        tree.insert("", "end", values=(name, qty, f"{sales:.2f}"))
    tree.pack(padx=10, pady=10)

    def export():
        try:
            n = db.export_report()
        except OSError as e:                 # e.g. report.csv is open in Excel
            messagebox.showerror("Export", f"Could not save: {e}", parent=win)
            return
        messagebox.showinfo("Exported", f"{n} rows saved to report.csv", parent=win)

    ttk.Button(win, text="Export CSV", command=export).pack(pady=(0, 10))


# ----------------------------------------------------------------------
# Left side: order form
# ----------------------------------------------------------------------
ttk.Label(left, text="Drink").grid(row=0, column=0, sticky="w")
ttk.Combobox(left, textvariable=item_var, values=list(products),
             state="readonly", width=18).grid(row=0, column=1, padx=5, pady=2)

ttk.Label(left, text="Quantity").grid(row=1, column=0, sticky="w")
ttk.Spinbox(left, from_=1, to=20, textvariable=qty_var,
            width=6).grid(row=1, column=1, sticky="w", padx=5, pady=2)

buttons = ttk.Frame(left)
buttons.grid(row=2, column=0, columnspan=2, pady=5)
ttk.Button(buttons, text="Add", command=add_item).pack(side="left", padx=3)
ttk.Button(buttons, text="Remove", command=remove_item).pack(side="left", padx=3)

cart_tree = ttk.Treeview(left, columns=("i", "q", "e"), show="headings", height=7)
for col, text, width in [("i", "Item", 140), ("q", "Qty", 50), ("e", "EGP", 80)]:
    cart_tree.heading(col, text=text)
    cart_tree.column(col, width=width)
cart_tree.grid(row=3, column=0, columnspan=2, pady=5)

pay_frame = ttk.Frame(left)
pay_frame.grid(row=4, column=0, columnspan=2)
for method in ("Cash", "Card", "InstaPay"):
    ttk.Radiobutton(pay_frame, text=method, value=method,
                    variable=pay_var).pack(side="left", padx=4)

total_lbl = ttk.Label(left, text="Total: 0.00 EGP", font=("Segoe UI", 12, "bold"))
total_lbl.grid(row=5, column=0, columnspan=2, pady=5)
ttk.Button(left, text="Pay", command=pay).grid(row=6, column=0, columnspan=2)

# ----------------------------------------------------------------------
# Right side: today's orders and reports
# ----------------------------------------------------------------------
ttk.Label(right, text="Today's orders",
          font=("Segoe UI", 11, "bold")).pack(anchor="w")
orders_tree = ttk.Treeview(right, columns=("id", "t", "p", "tot"),
                           show="headings", height=12)
for col, text, width in [("id", "#", 40), ("t", "Time", 60),
                         ("p", "Payment", 80), ("tot", "Total", 80)]:
    orders_tree.heading(col, text=text)
    orders_tree.column(col, width=width)
orders_tree.pack(pady=5)
ttk.Button(right, text="Reports", command=open_report).pack()

show_cart()
show_orders()
root.mainloop()