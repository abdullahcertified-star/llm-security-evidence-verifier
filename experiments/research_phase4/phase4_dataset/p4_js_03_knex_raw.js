async function filterInvoices(knex, req) {
  return knex.raw(`SELECT * FROM invoices WHERE org = '${req.body.org}'`);
}
