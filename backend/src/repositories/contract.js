// Contrato de persistência. Implementar este contrato para o banco oficial do DNIT.
// Nenhum SQL, driver ou credencial de banco foi presumido nesta etapa.
export class Repository {
  async listProcesses() { throw new Error('Not implemented'); }
  async getProcess(_id) { throw new Error('Not implemented'); }
  async saveProcess(_data) { throw new Error('Not implemented'); }
  async deleteProcess(_id) { throw new Error('Not implemented'); }
  async listTacs(_processId) { throw new Error('Not implemented'); }
  async getTac(_id) { throw new Error('Not implemented'); }
  async createTac(_data) { throw new Error('Not implemented'); }
  async updateTac(_id, _data) { throw new Error('Not implemented'); }
  async deleteTac(_id) { throw new Error('Not implemented'); }
  async getConfig() { throw new Error('Not implemented'); }
  async saveConfig(_data) { throw new Error('Not implemented'); }
  async listUsers() { throw new Error('Not implemented'); }
  async getUser(_id) { throw new Error('Not implemented'); }
  async createUser(_data) { throw new Error('Not implemented'); }
  async updateUser(_id, _data) { throw new Error('Not implemented'); }
  async deleteUser(_id) { throw new Error('Not implemented'); }
}
