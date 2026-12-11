function compileFilter(req) {
  const fn = new Function('item', req.body.expr);
  return fn;
}
