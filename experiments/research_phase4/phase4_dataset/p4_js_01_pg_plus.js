async function findCustomer(pool, req) {
  const q = "SELECT * FROM customers WHERE email = '" + req.query.email + "'";
  return pool.query(q);
}
