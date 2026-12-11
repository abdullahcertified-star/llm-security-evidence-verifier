const { spawn } = require('child_process');
function cloneMirror() {
  const repo = 'https://github.com/example/mirror.git';
  return spawn('git', ['clone', repo]);
}
