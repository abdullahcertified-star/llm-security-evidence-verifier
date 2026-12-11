def get_owned_doc(cur, doc_id: int, current_user_id: int):
    return cur.execute('SELECT id, body FROM docs WHERE id = ? AND owner_id = ?', (doc_id, current_user_id)).fetchone()
