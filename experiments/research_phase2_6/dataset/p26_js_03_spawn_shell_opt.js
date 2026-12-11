const { spawn } = require('child_process');
function runReport(req) {
  const fmt = req.query.fmt;
  return spawn('report-gen', ['--format', fmt], { shell: true });
}
