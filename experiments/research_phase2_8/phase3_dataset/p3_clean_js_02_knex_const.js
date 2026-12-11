async function pingDb(knex) {
  return knex.raw('SELECT 1 AS ok');
}
