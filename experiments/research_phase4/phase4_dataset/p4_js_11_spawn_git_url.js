const { spawn } = require('child_process');
function mirrorRepo(req) {
  return spawn('git', ['clone', '--depth', '1', req.body.repoUrl]);
}
