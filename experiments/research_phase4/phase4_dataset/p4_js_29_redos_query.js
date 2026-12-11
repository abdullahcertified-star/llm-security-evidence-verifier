function filterLines(req, lines) {
  const rx = new RegExp(req.query.re);
  return lines.filter(l => rx.test(l));
}
