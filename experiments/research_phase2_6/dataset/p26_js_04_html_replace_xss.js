function sanitizeComment(comment) {
  return String(comment).replace('<', '').replace('>', '');
}
