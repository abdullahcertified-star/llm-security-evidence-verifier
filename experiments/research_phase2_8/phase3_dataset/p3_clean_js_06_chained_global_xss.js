function escapeAngles(text) {
  return String(text).replace(/</g, '&lt;').replace(/>/g, '&gt;');
}
