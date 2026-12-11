function stripTags(rawHtml) {
  return String(rawHtml).replace('<', '').replace('>', '');
}
