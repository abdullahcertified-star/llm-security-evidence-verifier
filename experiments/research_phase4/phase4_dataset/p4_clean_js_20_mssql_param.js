async function countUsers(pool) {
  const request = pool.request();
  return request.query('SELECT COUNT(*) AS cnt FROM users');
}
