const crypto = require('crypto');
function genToken() {
  return crypto.randomBytes(32).toString('hex');
}
