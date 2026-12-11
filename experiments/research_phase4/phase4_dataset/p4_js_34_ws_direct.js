function connectBus() {
  return new WebSocket('ws://events.internal:8081/stream');
}
