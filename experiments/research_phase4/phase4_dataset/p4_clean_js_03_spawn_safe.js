const { spawn } = require('child_process');
function listLogs() {
  return spawn('ls', ['-la', '/var/log'], { shell: false });
}
