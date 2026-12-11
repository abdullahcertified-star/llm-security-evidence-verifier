function loadAdapter(req) {
  return require('./adapters/' + req.query.adapter);
}
