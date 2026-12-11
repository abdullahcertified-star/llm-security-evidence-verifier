function connectSecureSocket(host) {
  const uri = 'wss://' + String(host) + '/stream';
  return new WebSocket(uri);
}
