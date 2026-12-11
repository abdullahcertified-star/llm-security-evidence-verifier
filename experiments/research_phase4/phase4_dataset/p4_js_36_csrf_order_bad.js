function setupMiddleware(express) {
  express.csrf();
  express.methodOverride();
}
