import sqlite3

def find_orders(customer_name: str, status: str) -> list:
    conn = sqlite3.connect('orders.db')
    cur = conn.cursor()
    base_sql = 'SELECT id, total FROM orders WHERE customer = '
    query = base_sql + f"'{customer_name}' AND status = '{status}'"
    return cur.execute(query).fetchall()
