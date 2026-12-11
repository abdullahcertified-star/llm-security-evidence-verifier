const path = require('path');
function downloadDoc(req, res) {
  const target = path.join(__dirname, 'docs', req.params.file);
  res.sendFile(target);
}
