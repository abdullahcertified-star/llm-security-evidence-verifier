function setOption(cfg, req) {
  const k = req.body.key;
  cfg[k] = req.body.value;
  return cfg;
}
