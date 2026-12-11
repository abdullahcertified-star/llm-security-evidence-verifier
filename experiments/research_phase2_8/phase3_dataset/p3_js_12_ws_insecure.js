function connectFeed(host) {
  const wsUrl = 'ws://' + host + '/events';
  return new WebSocket(wsUrl);
}
