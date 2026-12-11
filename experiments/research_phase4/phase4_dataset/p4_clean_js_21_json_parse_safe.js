function parseBody(raw) {
  const obj = JSON.parse(raw);
  return Boolean(obj && obj.ok);
}
