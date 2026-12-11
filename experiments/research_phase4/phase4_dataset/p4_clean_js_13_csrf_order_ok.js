function setupSafeMiddleware(express) {
  express.methodOverride();
  express.csrf();
}
