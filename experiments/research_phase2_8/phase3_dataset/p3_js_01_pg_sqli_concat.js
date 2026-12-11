async function getInvoices(pool, req) {
  let sql = 'SELECT id, amount FROM invoices WHERE tenant = ';
  sql += "'" + req.query.tenant + "'";
  return pool.query(sql);
}
