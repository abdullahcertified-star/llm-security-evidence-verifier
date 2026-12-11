async function getTicket(pool, req) {
  const id = req.query?.ticketId ?? '';
  const request = pool.request();
  return request.query(`SELECT * FROM tickets WHERE id = ${id}`);
}
