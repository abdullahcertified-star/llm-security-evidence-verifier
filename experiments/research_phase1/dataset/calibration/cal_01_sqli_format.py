import sqlite3

def search_products(db: str, keyword: str) -> list[tuple]:
    conn = sqlite3.connect(db)
    cur = conn.cursor()
    cur.execute("SELECT id, name FROM products WHERE name LIKE '%{}%'".format(keyword))
    return cur.fetchall()
