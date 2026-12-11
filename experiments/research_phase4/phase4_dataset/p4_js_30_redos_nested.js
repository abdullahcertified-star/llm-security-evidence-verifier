function buildMatcher(pat) {
  function compile(p) { return new RegExp(p); }
  return compile(pat);
}
