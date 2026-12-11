async function findOrder(pool, orderId) {
  return pool.query('SELECT id, status FROM orders WHERE id = $1', [orderId]);
}
