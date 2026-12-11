const fs = require('fs');
const path = require('path');
function readSafe(baseDir, rel) {
  const p = path.resolve(baseDir, rel);
  if (!p.startsWith(baseDir)) throw new Error('Forbidden');
  return fs.readFileSync(p, 'utf8');
}
