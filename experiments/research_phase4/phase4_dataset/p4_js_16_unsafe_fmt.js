const util = require('util');
function formatAudit(req) {
  const fmt = 'User ' + req.query.name + ' logged from %s';
  return util.format(fmt, req.ip);
}
