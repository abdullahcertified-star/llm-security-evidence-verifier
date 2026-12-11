const fs = require('fs');
const path = require('path');
function streamLog(req) {
  function resolveLog(n) { return path.join('/var/log/app', n); }
  return fs.createReadStream(resolveLog(req.query.log));
}
