function openSecureWs(host) {
  return new WebSocket('wss://' + String(host) + '/feed');
}
