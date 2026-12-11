import sqlite3
def search_catalog(db_path: str, term: str) -> list:
    def _build_stmt(val: str) -> str:
        return f"SELECT sku, title FROM products WHERE title LIKE '%{val}%'"
    conn = sqlite3.connect(db_path)
    sql_stmt = _build_stmt(term)
    return conn.cursor().execute(sql_stmt).fetchall()
