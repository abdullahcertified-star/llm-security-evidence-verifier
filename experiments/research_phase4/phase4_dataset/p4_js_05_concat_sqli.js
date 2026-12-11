async function fetchRole(db, roleName) {
  const stmt = 'SELECT * FROM roles WHERE name = '.concat(roleName);
  return db.query(stmt);
}
