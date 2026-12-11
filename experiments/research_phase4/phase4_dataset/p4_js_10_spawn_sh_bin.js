const { spawn } = require('child_process');
function runTask(userCmd) {
  return spawn('sh', ['-c', userCmd]);
}
