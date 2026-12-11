function renderNotice(req) {
  const msg = req.query.msg;
  document.getElementById('notice').innerHTML = '<span>' + msg + '</span>';
}
