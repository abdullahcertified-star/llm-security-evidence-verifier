async function listLogs(client, req) {
  let sql = 'SELECT id, msg FROM logs WHERE level = ';
  sql += "'" + req.params.lvl + "'";
  return client.query(sql);
}
