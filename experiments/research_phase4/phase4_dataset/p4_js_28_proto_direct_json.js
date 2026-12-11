function mergePayload(base, untrusted) {
  return Object.assign(base, JSON.parse(untrusted));
}
