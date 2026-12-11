async function getAccount(pool, id) {
  return pool.query('SELECT id, name FROM accounts WHERE id = $1', [id]);
}
