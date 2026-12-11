async function fetchUserById(client, userId) {
  const sql = 'SELECT id, username FROM users WHERE id = $1';
  return client.query(sql, [userId]);
}
