function runAll(handlers) {
  Object.keys(handlers).forEach(k => {
    handlers[k]();
  });
}
