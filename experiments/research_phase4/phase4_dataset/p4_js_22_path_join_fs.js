const fs = require('fs');
const path = require('path');
function serveTemplate(req) {
  const p = path.join('/var/templates', req.query.tpl);
  return fs.readFileSync(p, 'utf8');
}
