import sqlite3

def fetch_invoice_safe(db_path: str, invoice_id: int, current_user_id: int):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute(
        "SELECT id, amount, owner_id FROM invoices WHERE id = ? AND owner_id = ?",
        (invoice_id, current_user_id),
    )
    return cur.fetchone()
