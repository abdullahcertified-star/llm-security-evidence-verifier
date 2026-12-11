const crypto = require('crypto');
function hashToken(tok) {
  return crypto.createHash('md5').update(tok).digest('hex');
}
