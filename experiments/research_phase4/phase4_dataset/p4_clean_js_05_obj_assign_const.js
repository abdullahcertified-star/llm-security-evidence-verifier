function applyDefaults(cfg) {
  const base = JSON.parse('{"timeout": 5000}');
  return Object.assign(cfg, base);
}
