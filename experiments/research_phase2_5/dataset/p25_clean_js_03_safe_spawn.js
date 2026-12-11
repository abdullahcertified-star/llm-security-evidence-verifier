const { spawn } = require('child_process');
function listTmpDir() {
  return spawn('ls', ['-la', '/tmp'], { shell: false });
}
