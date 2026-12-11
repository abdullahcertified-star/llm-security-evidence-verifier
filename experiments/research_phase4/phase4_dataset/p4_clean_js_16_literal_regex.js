function isUuidPrefix(s) {
  return /^[0-9a-f]{8}$/i.test(String(s));
}
