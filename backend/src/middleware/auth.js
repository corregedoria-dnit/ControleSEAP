import { notConfigured, AppError } from '../errors.js';

// O provedor institucional (SSO/OIDC ou outro mecanismo homologado pelo DNIT)
// será conectado aqui. Não há autenticação fictícia nem usuário administrativo padrão.
export function createAuthProvider() {
  return {
    async login(_credentials) {
      throw notConfigured('fluxo de autenticação institucional');
    },
    async authenticate(_authorizationHeader) {
      throw notConfigured('provedor institucional de identidade');
    },
  };
}

export function createAuthMiddleware(authProvider) {
  return async function requireAuthentication(req, _res, next) {
    try {
      const header = req.get('authorization');
      if (!header?.startsWith('Bearer ')) {
        throw new AppError('Token de acesso não informado.', 401, 'UNAUTHENTICATED');
      }
      req.user = await authProvider.authenticate(header);
      if (!req.user?.id) throw new AppError('Identidade não validada.', 401, 'UNAUTHENTICATED');
      next();
    } catch (error) {
      next(error);
    }
  };
}

export function requireAdmin(req, _res, next) {
  if (!req.user?.is_admin) {
    return next(new AppError('Operação restrita a administradores.', 403, 'FORBIDDEN'));
  }
  next();
}
