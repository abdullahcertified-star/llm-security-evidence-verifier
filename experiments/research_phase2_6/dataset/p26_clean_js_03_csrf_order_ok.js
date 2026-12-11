function configureApp(express) {
  express.methodOverride();
  express.csrf();
}
