"""Minimal Flask + pandas demo app with SQL buttons.

Features:
- Seeds an e-commerce style orders dataset into SQLite on first run
- Renders tables using pandas DataFrame -> HTML
- Buttons trigger predefined SQL queries to showcase SQL + Python
"""
from __future__ import annotations

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd
from flask import Flask, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def initialize_db() -> None:
    DB_PATH.touch(exist_ok=True)
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_date TEXT NOT NULL,
                customer_name TEXT NOT NULL,
                region TEXT NOT NULL,
                product TEXT NOT NULL,
                category TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price REAL NOT NULL,
                discount REAL NOT NULL,
                payment_method TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        # Seed only if empty
        count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        if count == 0:
            seed_orders(conn)


def seed_orders(conn: sqlite3.Connection, n: int = 150) -> None:
    random.seed(42)

    customers = [
        "Alice Nguyen",
        "Bob Smith",
        "Carlos Martinez",
        "Diana Chen",
        "Ethan Brown",
        "Fatemeh Rahimi",
        "Grace Lee",
        "Hassan Ali",
        "Isabella Rossi",
        "Jin Park",
        "Kavita Sharma",
        "Liam O'Connor",
        "Mina Hosseini",
        "Noah Davis",
        "Olivia Wilson",
        "Parsa Ahmadi",
        "Qi Zhang",
        "Rafael Silva",
        "Sara Johnson",
        "Thomas Müller",
    ]
    regions = ["NA", "EMEA", "APAC", "LATAM"]
    payment_methods = ["Card", "Wallet", "Bank", "COD"]
    statuses = ["Paid", "Pending", "Cancelled", "Refunded"]

    # product catalog (name, category, base_price)
    catalog = [
        ("Wireless Mouse", "Electronics", 24.99),
        ("Bluetooth Headphones", "Electronics", 79.9),
        ("4K Monitor", "Electronics", 349.0),
        ("Mechanical Keyboard", "Electronics", 119.0),
        ("Running Shoes", "Apparel", 89.5),
        ("Hoodie", "Apparel", 49.0),
        ("Smartwatch", "Electronics", 199.0),
        ("Espresso Machine", "Home", 259.0),
        ("Air Fryer", "Home", 139.0),
        ("Vacuum Cleaner", "Home", 179.0),
        ("Yoga Mat", "Sports", 25.0),
        ("Dumbbell Set", "Sports", 79.0),
        ("Tent 2P", "Outdoors", 129.0),
        ("Camping Stove", "Outdoors", 55.0),
        ("Office Chair", "Home", 189.0),
    ]

    start_day = date(2025, 1, 5)
    rows = []
    for i in range(n):
        od = start_day + timedelta(days=random.randint(0, 85))
        customer = random.choice(customers)
        region = random.choice(regions)
        product, category, base_price = random.choice(catalog)
        quantity = random.choice([1, 1, 1, 2, 2, 3, 4])
        unit_price = round(base_price * random.uniform(0.9, 1.15), 2)
        discount = random.choice([0.0, 0.0, 0.05, 0.1, 0.15])
        payment = random.choice(payment_methods)
        status = random.choices(statuses, weights=[70, 20, 5, 5], k=1)[0]
        rows.append(
            (
                od.isoformat(),
                customer,
                region,
                product,
                category,
                quantity,
                unit_price,
                discount,
                payment,
                status,
            )
        )

    conn.executemany(
        """
        INSERT INTO orders (
            order_date, customer_name, region, product, category,
            quantity, unit_price, discount, payment_method, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()


def run_sql(sql: str) -> pd.DataFrame:
    with get_conn() as conn:
        return pd.read_sql_query(sql, conn)


def dataset_size() -> int:
    with get_conn() as conn:
        return conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]


QUERY_MAP: Dict[str, Tuple[str, str]] = {
    "all": (
        """
        SELECT
            id AS order_id,
            order_date,
            customer_name,
            region,
            product,
            category,
            quantity,
            unit_price,
            discount,
            payment_method,
            status,
            ROUND(quantity*unit_price*(1-discount), 2) AS revenue
        FROM orders
        ORDER BY order_date DESC, order_id DESC
        LIMIT 150
        """,
        "All Orders",
    ),
    "top_products": (
        """
        SELECT product,
               SUM(quantity) AS qty,
               ROUND(SUM(quantity*unit_price*(1-discount)), 2) AS revenue
        FROM orders
        GROUP BY product
        ORDER BY revenue DESC
        LIMIT 10
        """,
        "Top Products by Revenue",
    ),
    "monthly_sales": (
        """
        SELECT substr(order_date, 1, 7) AS month,
               COUNT(*) AS orders,
               ROUND(SUM(quantity*unit_price*(1-discount)), 2) AS revenue
        FROM orders
        GROUP BY month
        ORDER BY month
        """,
        "Monthly Sales",
    ),
    "region_breakdown": (
        """
        SELECT region,
               COUNT(*) AS orders,
               ROUND(SUM(quantity*unit_price*(1-discount)), 2) AS revenue
        FROM orders
        GROUP BY region
        ORDER BY revenue DESC
        """,
        "Sales by Region",
    ),
    "avg_order_value": (
        """
        SELECT ROUND(AVG(quantity*unit_price*(1-discount)), 2) AS avg_order_value
        FROM orders
        """,
        "Average Order Value",
    ),
    "high_value": (
        """
        SELECT id AS order_id, order_date, customer_name, product,
               quantity, unit_price,
               ROUND(quantity*unit_price*(1-discount), 2) AS revenue
        FROM orders
        WHERE (quantity*unit_price*(1-discount)) > 500
        ORDER BY revenue DESC
        """,
        "High-Value Orders (> $500)",
    ),
    "repeat_customers": (
        """
        SELECT customer_name,
               COUNT(*) AS orders,
               ROUND(SUM(quantity*unit_price*(1-discount)), 2) AS revenue
        FROM orders
        GROUP BY customer_name
        HAVING COUNT(*) > 1
        ORDER BY orders DESC, revenue DESC
        """,
        "Repeat Customers",
    ),
    "category_performance": (
        """
        SELECT category,
               SUM(quantity) AS qty,
               ROUND(SUM(quantity*unit_price*(1-discount)), 2) AS revenue
        FROM orders
        GROUP BY category
        ORDER BY revenue DESC
        """,
        "Category Performance",
    ),
    "status_breakdown": (
        """
        SELECT status,
               COUNT(*) AS orders,
               ROUND(SUM(quantity*unit_price*(1-discount)), 2) AS revenue
        FROM orders
        GROUP BY status
        ORDER BY orders DESC
        """,
        "Status Breakdown",
    ),
}


app = Flask(__name__)
initialize_db()


@app.route("/")
def index():
    sql, title = QUERY_MAP["all"]
    df = run_sql(sql)
    return render_template(
        "index.html",
        title=title,
        last_sql=sql,
        table_html=df.to_html(classes="dataframe", index=False),
        total_rows=dataset_size(),
    )


@app.route("/run", methods=["POST"])
def run_query():
    q = request.form.get("q", "all")
    sql, title = QUERY_MAP.get(q, QUERY_MAP["all"])
    df = run_sql(sql)
    return render_template(
        "index.html",
        title=title,
        last_sql=sql,
        table_html=df.to_html(classes="dataframe", index=False),
        total_rows=dataset_size(),
    )


if __name__ == "__main__":
    app.run(debug=True)

