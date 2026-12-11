function loadDefaults(target) {
  const defaults = JSON.parse('{"retries": 3}');
  return Object.assign(target, defaults);
}
