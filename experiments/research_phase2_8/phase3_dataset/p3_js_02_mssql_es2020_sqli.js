async function lookupAccount(pool, req) {
  const acct = req.query?.acct ?? '';
  const reqObj = pool.request();
  return reqObj.query(`SELECT * FROM accounts WHERE code = '${acct}'`);
}
