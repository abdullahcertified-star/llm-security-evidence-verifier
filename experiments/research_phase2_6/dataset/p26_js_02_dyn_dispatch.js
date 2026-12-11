function handleAction(req) {
  const handlers = { ping: () => 'pong' };
  const op = req.body.op;
  return handlers[op](req.body.args);
}
