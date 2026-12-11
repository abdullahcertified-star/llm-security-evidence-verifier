import sqlite3

def fetch_invoice(db_path: str, invoice_id: int, current_user_id: int):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("SELECT id, amount, owner_id FROM invoices WHERE id = ?", (invoice_id,))
    return cur.fetchone()
