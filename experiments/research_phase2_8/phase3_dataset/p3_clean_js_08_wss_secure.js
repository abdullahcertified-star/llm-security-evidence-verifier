function openSecureChannel(host) {
  return new WebSocket('wss://' + String(host) + '/ws');
}
