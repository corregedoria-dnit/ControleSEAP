export function notFoundHandler(_req, res) {
  res.status(404).json({ error: { code: 'ROUTE_NOT_FOUND', message: 'Rota não encontrada.' } });
}

export function errorHandler(error, _req, res, _next) {
  const status = Number.isInteger(error.status) ? error.status : 500;
  const body = {
    error: {
      code: error.code || 'INTERNAL_ERROR',
      message: status >= 500 && status !== 503 ? 'Erro interno do servidor.' : error.message,
    },
  };
  if (error.details) body.error.details = error.details;
  if (status >= 500 && status !== 503) console.error(error);
  res.status(status).json(body);
}
