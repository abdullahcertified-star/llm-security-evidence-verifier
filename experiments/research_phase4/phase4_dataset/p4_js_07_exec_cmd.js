const { exec } = require('child_process');
function digDomain(req, cb) {
  return exec('dig ' + req.query.domain, cb);
}
