import sqlite3

def get_order_by_ref(db_path: str, ref_code: str):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    sql = "SELECT id, total FROM orders WHERE ref = '" + ref_code + "'"
    cur.execute(sql)
    return cur.fetchone()
