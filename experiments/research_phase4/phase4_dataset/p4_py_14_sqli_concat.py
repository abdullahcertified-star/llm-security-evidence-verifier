def delete_session(cur, sid: str) -> None:
    q = "DELETE FROM sessions WHERE id = '" + sid + "'"
    cur.execute(q)
