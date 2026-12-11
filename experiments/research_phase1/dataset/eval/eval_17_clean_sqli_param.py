import sqlite3

def get_order_safe(db_path: str, ref_code: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id, total FROM orders WHERE ref = ?", (ref_code,))
    return cur.fetchone()
