function runRule(req) {
  const expr = req.body.ruleExpr;
  return eval('(' + expr + ')');
}
