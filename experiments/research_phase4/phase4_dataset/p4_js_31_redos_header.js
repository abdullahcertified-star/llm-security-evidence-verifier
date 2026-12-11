function checkHeader(req, val) {
  const pat = req.headers['x-filter'];
  return new RegExp(pat).test(val);
}
