import 'dotenv/config';

const parseOrigins = (value = '') => value.split(',').map((item) => item.trim()).filter(Boolean);

export const config = Object.freeze({
  nodeEnv: process.env.NODE_ENV || 'development',
  port: Number.parseInt(process.env.PORT || '3000', 10),
  apiBasePath: process.env.API_BASE_PATH || '/api/v1',
  corsOrigins: parseOrigins(process.env.CORS_ORIGINS || 'http://localhost:8080'),
  authProvider: process.env.AUTH_PROVIDER || 'unconfigured',
  dataProvider: process.env.DATA_PROVIDER || 'unconfigured',
});

if (!Number.isInteger(config.port) || config.port < 1 || config.port > 65535) {
  throw new Error('PORT deve ser uma porta TCP válida.');
}
