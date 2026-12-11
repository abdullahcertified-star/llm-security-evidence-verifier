const actions = { ping: (x) => x };
function safeDispatch(req) {
  const key = req.body.op;
  if (!actions.hasOwnProperty(key)) return null;
  return actions[key](req.body.arg);
}
