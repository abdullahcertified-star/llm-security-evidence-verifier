const fs = require('fs');
const path = require('path');
function saveArtifact(req, data) {
  const dest = path.resolve('/tmp/artifacts', req.body.name);
  fs.writeFileSync(dest, data);
}
