async function runReport(pool, req) {
  function makeQuery(dept) {
    return `SELECT count(*) FROM staff WHERE dept = '${dept}'`;
  }
  return pool.execute(makeQuery(req.query.dept));
}
