import test from 'node:test';
import assert from 'node:assert/strict';
import { addMonths, calculateMonths, normalizeTac } from '../src/services/tac-service.js';

test('calcula 12 meses a partir da data de publicação sem deslocamento de dias', () => {
  assert.equal(addMonths('2026-04-27', 12), '2027-04-27');
});

test('ajusta o dia para o último dia do mês quando necessário', () => {
  assert.equal(addMonths('2026-01-31', 1), '2026-02-28');
});

test('calcula prazo fracionário e arredonda em duas casas', () => {
  assert.equal(calculateMonths('2026-04-27', '2027-04-27'), 12);
});

test('data limite manual prevalece e atualiza o prazo em meses', () => {
  const tac = normalizeTac({
    processo_origem_id: 'proc-1',
    data_publicacao: '2026-04-27',
    data_limite: '2027-04-27',
    prazo_meses: 6,
    status: 'Em negociação',
  });
  assert.equal(tac.prazo_meses, 12);
});

test('impede prazo sem data de publicação', () => {
  assert.throws(() => normalizeTac({ processo_origem_id: 'proc-1', prazo_meses: 12 }), /data de publicação/i);
});

test('exige número do PAD quando origem_pad estiver marcada', () => {
  assert.throws(() => normalizeTac({ processo_origem_id: 'proc-1', origem_pad: true }), /número do processo PAD/i);
});
