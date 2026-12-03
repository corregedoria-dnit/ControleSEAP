import { Router } from 'express';
import { AppError } from '../errors.js';
import { requireAdmin } from '../middleware/auth.js';
import { createProcessService } from '../services/process-service.js';
import { createTacService } from '../services/tac-service.js';

export function createApiRouter({ repository, authMiddleware }) {
  const router = Router();
  const auth = Router();
  const processes = Router();
  const tacs = Router();
  const users = Router();
  const config = Router();
  const processService = createProcessService(repository);
  const tacService = createTacService(repository);

  router.get('/health', (_req, res) => res.json({ status: 'ok', service: 'seap-backend', database: 'not-configured' }));
  auth.post('/login', async (req, res, next) => { try {
    if (!req.body?.username || !req.body?.password) throw new AppError('Usuário e senha são obrigatórios.', 400, 'VALIDATION_ERROR');
    const session = await repository.login?.(req.body) ?? await Promise.reject(new AppError('Fluxo de autenticação ainda não configurado.', 503, 'INTEGRATION_NOT_CONFIGURED'));
    res.json({ data: session });
  } catch (e) { next(e); } });
  router.use('/auth', auth);
  router.use(authMiddleware);

  processes.get('/', async (_req, res, next) => { try { res.json({ data: await processService.list() }); } catch (e) { next(e); } });
  processes.get('/:id', async (req, res, next) => { try { res.json({ data: await processService.get(req.params.id) }); } catch (e) { next(e); } });
  processes.put('/:id', async (req, res, next) => { try {
    if (req.body?.id && String(req.body.id) !== req.params.id) throw new AppError('O ID do corpo diverge do ID da URL.', 400, 'VALIDATION_ERROR');
    res.json({ data: await processService.save({ ...req.body, id: req.params.id }) });
  } catch (e) { next(e); } });
  processes.post('/', async (req, res, next) => { try { res.status(201).json({ data: await processService.save(req.body) }); } catch (e) { next(e); } });
  processes.delete('/:id', async (req, res, next) => { try { await processService.remove(req.params.id); res.status(204).end(); } catch (e) { next(e); } });

  tacs.get('/', async (req, res, next) => { try { res.json({ data: await tacService.list(req.query.processo_origem_id) }); } catch (e) { next(e); } });
  tacs.get('/:id', async (req, res, next) => { try { res.json({ data: await tacService.get(req.params.id) }); } catch (e) { next(e); } });
  tacs.post('/', async (req, res, next) => { try { res.status(201).json({ data: await tacService.create(req.body) }); } catch (e) { next(e); } });
  tacs.patch('/:id', async (req, res, next) => { try { res.json({ data: await tacService.update(req.params.id, req.body) }); } catch (e) { next(e); } });
  tacs.delete('/:id', async (req, res, next) => { try { await tacService.remove(req.params.id); res.status(204).end(); } catch (e) { next(e); } });

  config.get('/', async (_req, res, next) => { try { res.json({ data: await repository.getConfig() }); } catch (e) { next(e); } });
  config.put('/', async (req, res, next) => { try { res.json({ data: await repository.saveConfig(req.body) }); } catch (e) { next(e); } });

  users.get('/', requireAdmin, async (_req, res, next) => { try {
    const rows = await repository.listUsers();
    res.json({ data: rows.map(({ password, senha, password_hash, ...safe }) => safe) });
  } catch (e) { next(e); } });
  users.get('/me', async (req, res) => res.json({ data: req.user }));
  users.post('/', requireAdmin, async (req, res, next) => { try {
    if (!req.body?.username || !req.body?.nome_completo) throw new AppError('Nome completo e usuário são obrigatórios.', 400, 'VALIDATION_ERROR');
    const created = await repository.createUser({ ...req.body, senha: undefined, password: undefined });
    const { senha, password, password_hash, ...safe } = created;
    res.status(201).json({ data: safe });
  } catch (e) { next(e); } });
  users.patch('/:id', async (req, res, next) => { try {
    if (!req.user.is_admin && String(req.user.id) !== req.params.id) throw new AppError('Você só pode editar o próprio cadastro.', 403, 'FORBIDDEN');
    const payload = { ...req.body };
    if (!req.user.is_admin) delete payload.is_admin;
    const updated = await repository.updateUser(req.params.id, payload);
    const { senha, password, password_hash, ...safe } = updated;
    res.json({ data: safe });
  } catch (e) { next(e); } });
  users.delete('/:id', requireAdmin, async (req, res, next) => { try {
    if (String(req.user.id) === req.params.id) throw new AppError('Não é permitido excluir o próprio usuário administrador.', 400, 'VALIDATION_ERROR');
    await repository.deleteUser(req.params.id); res.status(204).end();
  } catch (e) { next(e); } });

  router.use('/processos', processes);
  router.use('/tacs', tacs);
  router.use('/configuracoes', config);
  router.use('/usuarios', users);
  return router;
}
