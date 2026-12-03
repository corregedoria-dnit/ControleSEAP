import express from 'express';
import helmet from 'helmet';
import cors from 'cors';
import { config } from './config.js';
import { createRepository } from './repositories/provider.js';
import { createAuthProvider, createAuthMiddleware } from './middleware/auth.js';
import { createApiRouter } from './routes/index.js';
import { errorHandler, notFoundHandler } from './middleware/error-handler.js';

export function createApp({ repository = createRepository(), authProvider = createAuthProvider() } = {}) {
  const app = express();
  app.disable('x-powered-by');
  app.use(helmet());
  app.use(cors({
    origin(origin, callback) {
      if (!origin || config.corsOrigins.includes(origin)) return callback(null, true);
      return callback(new Error('Origem não autorizada pelo CORS.'));
    },
    methods: ['GET','POST','PUT','PATCH','DELETE','OPTIONS'],
    allowedHeaders: ['Content-Type','Authorization'],
  }));
  app.use(express.json({ limit: '2mb' }));
  app.get('/health', (_req, res) => res.json({ status: 'ok', service: 'seap-backend', database: 'not-configured' }));
  app.use(config.apiBasePath, createApiRouter({
    repository,
    authMiddleware: createAuthMiddleware(authProvider),
    authProvider,
  }));
  app.use(notFoundHandler);
  app.use(errorHandler);
  return app;
}
