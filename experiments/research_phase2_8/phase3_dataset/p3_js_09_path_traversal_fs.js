const fs = require('fs');
const path = require('path');
function downloadAsset(req, res) {
  const filePath = path.join('/srv/assets', req.query.file);
  return fs.readFileSync(filePath, 'utf8');
}
