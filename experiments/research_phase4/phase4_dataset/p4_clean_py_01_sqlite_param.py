import sqlite3
def get_item(db_path: str, item_id: int) -> tuple | None:
    conn = sqlite3.connect(db_path)
    return conn.cursor().execute('SELECT id, name FROM items WHERE id = ?', (item_id,)).fetchone()
