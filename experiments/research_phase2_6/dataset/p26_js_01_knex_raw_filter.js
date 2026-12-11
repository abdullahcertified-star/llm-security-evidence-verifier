async function searchOrders(knex, req) {
  const term = req.query.q;
  return knex.raw(`SELECT * FROM orders WHERE customer = '${term}'`);
}
