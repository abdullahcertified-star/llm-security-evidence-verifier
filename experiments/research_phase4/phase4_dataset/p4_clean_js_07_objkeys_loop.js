function initPlugins(plugins) {
  Object.keys(plugins).forEach(name => {
    plugins[name]();
  });
}
