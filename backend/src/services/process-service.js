import { AppError, notFound } from '../errors.js';

const BOOLEAN_FIELDS = ['op_policial','possui_inquerito','cad_epad','prioritario'];
const ARRAY_FIELDS = ['acusados','resultados_acusados','relacionados','diligencias'];
const STATUSES = [
  'Cadastrado','Aguardando Distribuição','Em análise',
  'Pendente de análise do(a) Corregedor(a)','TAC','Suspenso','Concluído',
];

export function normalizeProcess(input) {
  if (!input || typeof input !== 'object' || Array.isArray(input)) {
    throw new AppError('O corpo da requisição deve ser um objeto.', 400, 'VALIDATION_ERROR');
  }
  const data = { ...input };
  for (const field of BOOLEAN_FIELDS) if (field in data) data[field] = Boolean(data[field]);
  for (const field of ARRAY_FIELDS) {
    if (field in data && data[field] != null && !Array.isArray(data[field])) {
      throw new AppError(`O campo ${field} deve ser uma lista.`, 400, 'VALIDATION_ERROR');
    }
  }
  if (data.status_manual && !STATUSES.includes(data.status_manual)) {
    throw new AppError('Status manual do processo inválido.', 400, 'VALIDATION_ERROR');
  }
  if (data.acusados?.length === 0) data.acusados = [];
  if (data.resultados_acusados?.length === 0) data.resultados_acusados = [];
  if (data.relacionados?.length === 0) data.relacionados = [];
  if (data.diligencias?.length === 0) data.diligencias = [];
  if (!data.op_policial) data.op_policial_detalhes = null;
  if (!data.possui_inquerito) data.inquerito_detalhes = null;
  if (!data.cad_epad) data.epad_detalhes = null;
  return data;
}

export function createProcessService(repository) {
  return {
    list() { return repository.listProcesses(); },
    async get(id) {
      const process = await repository.getProcess(id);
      if (!process) throw notFound('Processo não encontrado.');
      return process;
    },
    save(input) { return repository.saveProcess(normalizeProcess(input)); },
    async remove(id) {
      const process = await repository.getProcess(id);
      if (!process) throw notFound('Processo não encontrado.');
      return repository.deleteProcess(id);
    },
  };
}
