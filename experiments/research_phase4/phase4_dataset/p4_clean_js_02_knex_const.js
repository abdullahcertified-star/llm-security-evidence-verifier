async function healthCheck(knex) {
  return knex.raw('SELECT 1 AS alive');
}
