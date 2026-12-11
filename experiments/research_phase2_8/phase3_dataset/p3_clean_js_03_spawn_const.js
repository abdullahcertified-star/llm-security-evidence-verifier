const { spawn } = require('child_process');
function checkGitVersion() {
  return spawn('git', ['--version'], { shell: false });
}
