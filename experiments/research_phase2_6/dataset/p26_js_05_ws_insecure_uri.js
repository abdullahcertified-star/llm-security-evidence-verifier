function openTelemetry(host) {
  const endpoint = 'ws://' + host + '/metrics';
  return new WebSocket(endpoint);
}
