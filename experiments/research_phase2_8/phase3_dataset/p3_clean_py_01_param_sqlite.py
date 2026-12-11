import sqlite3

def fetch_user(user_id: int) -> tuple | None:
    conn = sqlite3.connect('app.db')
    cur = conn.cursor()
    cur.execute('SELECT id, name FROM users WHERE id = ?', (user_id,))
    return cur.fetchone()
