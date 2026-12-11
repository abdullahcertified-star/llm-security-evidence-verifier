function applyPrefs(prefs, req) {
  const parsed = JSON.parse(req.body.raw);
  return Object.assign(prefs, parsed);
}
