import sqlite3

def delete_audit_entry(db_path: str, actor: str) -> None:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("DELETE FROM audit_log WHERE actor = '%s'" % actor)
    conn.commit()
