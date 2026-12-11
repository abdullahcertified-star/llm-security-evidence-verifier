const { execSync } = require('child_process');
function nodeVersion() {
  return execSync('node --version').toString();
}
