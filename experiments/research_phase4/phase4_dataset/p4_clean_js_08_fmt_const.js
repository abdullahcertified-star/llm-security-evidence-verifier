const util = require('util');
function logEvent(ip) {
  return util.format('Request from %s', ip);
}
