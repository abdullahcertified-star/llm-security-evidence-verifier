function matchHeader(req, value) {
  const pat = req.query.pattern;
  const re = new RegExp(pat);
  return re.test(value);
}
