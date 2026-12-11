function invokeAction(req) {
  const ops = { echo: (x) => x };
  return ops[req.body.action](req.body.arg);
}
