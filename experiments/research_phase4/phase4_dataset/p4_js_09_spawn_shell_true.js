const { spawn } = require('child_process');
function renderPdf(req) {
  return spawn('wkhtmltopdf', [req.query.url, 'out.pdf'], { shell: true });
}
