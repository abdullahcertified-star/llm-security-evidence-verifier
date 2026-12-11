const { execSync } = require('child_process');
function pingHost(req) {
  const host = req.query.host;
  return execSync('ping -c 1 ' + host).toString();
}
