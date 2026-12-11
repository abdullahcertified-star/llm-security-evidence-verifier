function dispatchRpc(req) {
  const rpc = { status: () => 'ok' };
  const method = req.body.method;
  return rpc[method](req.body.params);
}
