const { spawn } = require('child_process');
function convertMedia(req) {
  const preset = req.body.preset;
  return spawn('ffmpeg', ['-i', 'in.mp4', '-preset', preset], { shell: true });
}
