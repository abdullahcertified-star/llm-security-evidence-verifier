function mergeSettings(baseCfg, req) {
  const overrides = JSON.parse(req.body.settings);
  return Object.assign(baseCfg, overrides);
}
