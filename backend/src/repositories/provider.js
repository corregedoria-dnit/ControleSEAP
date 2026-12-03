import { notConfigured } from '../errors.js';

// Adaptador padrão deliberadamente desconectado. Substituir por um adaptador
// PostgreSQL/serviço de dados do DNIT após receber documentação e ambiente homologado.
const methods = [
  'listProcesses','getProcess','saveProcess','deleteProcess',
  'listTacs','getTac','createTac','updateTac','deleteTac',
  'getConfig','saveConfig','listUsers','getUser','createUser','updateUser','deleteUser',
];

export function createRepository() {
  const repository = {};
  for (const method of methods) {
    repository[method] = async () => { throw notConfigured('adaptador de banco de dados'); };
  }
  return repository;
}
