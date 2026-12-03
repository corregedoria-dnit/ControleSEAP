import { AppError, notFound } from '../errors.js';

const isoDate = (value) => {
  if (value == null || value === '') return null;
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) throw new AppError('Data inválida. Use AAAA-MM-DD.', 400, 'VALIDATION_ERROR');
  const date = new Date(`${value}T00:00:00.000Z`);
  if (Number.isNaN(date.getTime()) || date.toISOString().slice(0, 10) !== value) {
    throw new AppError('Data inválida.', 400, 'VALIDATION_ERROR');
  }
  return date;
};

export function addMonths(dateValue, monthsValue) {
  const start = isoDate(dateValue);
  const months = Number(monthsValue);
  if (!start || !Number.isFinite(months) || months < 0) {
    throw new AppError('Informe data de publicação e prazo em meses não negativo.', 400, 'VALIDATION_ERROR');
  }
  const whole = Math.floor(months);
  const fraction = months - whole;
  const anchor = (offset) => {
    const first = new Date(Date.UTC(start.getUTCFullYear(), start.getUTCMonth() + offset, 1));
    const lastDay = new Date(Date.UTC(first.getUTCFullYear(), first.getUTCMonth() + 1, 0)).getUTCDate();
    return new Date(Date.UTC(first.getUTCFullYear(), first.getUTCMonth(), Math.min(start.getUTCDate(), lastDay)));
  };
  const base = anchor(whole);
  if (!fraction) return base.toISOString().slice(0, 10);
  const next = anchor(whole + 1);
  return new Date(base.getTime() + Math.round((next.getTime() - base.getTime()) * fraction)).toISOString().slice(0, 10);
}

export function calculateMonths(startValue, endValue) {
  const start = isoDate(startValue);
  const end = isoDate(endValue);
  if (!start || !end || end < start) return null;
  let whole = (end.getUTCFullYear() - start.getUTCFullYear()) * 12 + end.getUTCMonth() - start.getUTCMonth();
  while (whole > 0 && addMonths(startValue, whole) > endValue) whole--;
  const anchor = new Date(`${addMonths(startValue, whole)}T00:00:00.000Z`);
  const next = new Date(`${addMonths(startValue, whole + 1)}T00:00:00.000Z`);
  return Math.round((whole + (end.getTime() - anchor.getTime()) / (next.getTime() - anchor.getTime())) * 100) / 100;
}

export function normalizeTac(input, { partial = false } = {}) {
  const data = { ...input };
  if (!partial && !String(data.processo_origem_id || '').trim()) {
    throw new AppError('O identificador do Processo de Admissibilidade é obrigatório.', 400, 'VALIDATION_ERROR');
  }
  const allowedStatuses = ['Em negociação', 'TAC proposto e aceito', 'Celebrado', 'Finalizado', 'TAC proposto e não aceito'];
  if (!partial || 'status' in data) {
    data.status = data.status || 'Em negociação';
    if (!allowedStatuses.includes(data.status)) throw new AppError('Status de TAC inválido.', 400, 'VALIDATION_ERROR');
  }
  if (!partial || 'origem_pad' in data) data.origem_pad = Boolean(data.origem_pad);
  if (!partial || 'cadastrado_epad' in data) data.cadastrado_epad = Boolean(data.cadastrado_epad);
  if (data.origem_pad && !String(data.processo_pad || '').trim()) {
    throw new AppError('Informe o número do processo PAD quando a origem for um PAD.', 400, 'VALIDATION_ERROR');
  }
  if (!data.origem_pad && 'processo_pad' in data) data.processo_pad = null;

  for (const field of ['data_proposta','data_status','data_assinatura','data_publicacao','data_limite','data_finalizacao']) {
    if (field in data) { isoDate(data[field]); data[field] = data[field] || null; }
  }
  if (data.prazo_meses !== undefined && data.prazo_meses !== null && data.prazo_meses !== '') {
    data.prazo_meses = Number(data.prazo_meses);
    if (!Number.isFinite(data.prazo_meses) || data.prazo_meses < 0) throw new AppError('O prazo deve ser informado em meses e não pode ser negativo.', 400, 'VALIDATION_ERROR');
  } else if ('prazo_meses' in data) data.prazo_meses = null;

  if (!partial || 'data_publicacao' in data || 'prazo_meses' in data || 'data_limite' in data) {
    const publication = data.data_publicacao;
    if ((data.prazo_meses != null || data.data_limite) && !publication) {
      throw new AppError('A data de publicação é obrigatória para calcular o prazo de cumprimento.', 400, 'VALIDATION_ERROR');
    }
    if (publication && data.prazo_meses != null && !data.data_limite) {
      data.data_limite = addMonths(publication, data.prazo_meses);
    } else if (publication && data.data_limite) {
      const calculated = calculateMonths(publication, data.data_limite);
      if (calculated === null) throw new AppError('A data limite não pode ser anterior à data de publicação.', 400, 'VALIDATION_ERROR');
      // A data limite informada manualmente prevalece e atualiza o prazo em meses.
      data.prazo_meses = calculated;
    }
  }
  if (data.status === 'Celebrado' && !data.data_assinatura) throw new AppError('Informe a data de assinatura para um TAC celebrado.', 400, 'VALIDATION_ERROR');
  if (data.status === 'Finalizado' && !data.data_finalizacao) throw new AppError('Informe a data de finalização para um TAC finalizado.', 400, 'VALIDATION_ERROR');
  return data;
}

export function createTacService(repository) {
  return {
    async list(processId) { return repository.listTacs(processId); },
    async get(id) {
      const tac = await repository.getTac(id);
      if (!tac) throw notFound('TAC não encontrado.');
      return tac;
    },
    async create(input) { return repository.createTac(normalizeTac(input)); },
    async update(id, input) {
      const existing = await repository.getTac(id);
      if (!existing) throw notFound('TAC não encontrado.');
      return repository.updateTac(id, normalizeTac({ ...existing, ...input }, { partial: false }));
    },
    async remove(id) {
      const existing = await repository.getTac(id);
      if (!existing) throw notFound('TAC não encontrado.');
      return repository.deleteTac(id);
    },
  };
}
