function openStream(host) {
  const proto = 'ws://';
  const uri = proto + host + '/live';
  return new WebSocket(uri);
}
