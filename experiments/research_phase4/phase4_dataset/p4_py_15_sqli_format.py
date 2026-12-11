def export_audit_rows(cursor, actor_name: str) -> list:
    stmt = "SELECT ts, action FROM audit_log WHERE actor = '{}'".format(actor_name)
    return cursor.execute(stmt).fetchall()
