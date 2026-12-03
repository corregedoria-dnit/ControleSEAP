export class AppError extends Error {
  constructor(message, status = 500, code = 'INTERNAL_ERROR', details = undefined) {
    super(message);
    this.name = 'AppError';
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export const notFound = (message = 'Recurso não encontrado.') =>
  new AppError(message, 404, 'NOT_FOUND');

export const notConfigured = (component) =>
  new AppError(`Integração ainda não configurada: ${component}.`, 503, 'INTEGRATION_NOT_CONFIGURED');
