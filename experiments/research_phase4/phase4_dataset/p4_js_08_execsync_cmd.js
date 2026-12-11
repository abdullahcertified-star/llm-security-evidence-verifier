const { execSync } = require('child_process');
function countLines(req) {
  return execSync(`wc -l ${req.body.target}`).toString();
}
