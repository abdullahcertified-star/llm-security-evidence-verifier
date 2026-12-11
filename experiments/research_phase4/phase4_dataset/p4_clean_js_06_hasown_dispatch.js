const handlers = { ping: () => 'ok' };
function runHandler(req) {
  const k = req.body.op;
  if (!handlers.hasOwnProperty(k)) return null;
  return handlers[k](req.body.arg);
}
