# SEAP Backend

API REST inicial para separar as rotinas de servidor do frontend atual.

## Escopo implementado nesta etapa

- Estrutura de API versionada em `/api/v1`.
- Rotas para processos, TACs, configurações e usuários.
- Serviços de domínio para normalização/validação de processos e TACs.
- Regra de prazo de TAC calculada a partir da **data de publicação**, em meses, com ajuste de fim de mês e suporte a prazo fracionário.
- Data limite informada manualmente prevalece e recalcula o prazo em meses.
- Middleware de autenticação, autorização administrativa, CORS, cabeçalhos de segurança e tratamento uniforme de erros.
- Contrato de repositório para isolar a persistência.

## O que permanece intencionalmente em aberto

1. **Banco de dados:** nenhum driver, SQL ou string de conexão foi escolhido. O adaptador em `src/repositories/provider.js` responde HTTP 503 até ser substituído pelo adaptador da plataforma oficial do DNIT.
2. **Identidade:** o middleware delega a validação do Bearer token ao provedor institucional. A integração SSO/OIDC precisa ser definida com a equipe responsável pelo ambiente DNIT.
3. **Persistência e transações:** chaves, relacionamentos, constraints, índices, estratégia de migração e transações precisam ser homologados contra o modelo oficial.
4. **Tempo real:** o frontend atual usa Supabase Realtime. Nesta primeira versão não há WebSocket/SSE; será necessário definir o mecanismo institucional de atualização.
5. **Relatórios e exportações:** regras e cálculos de relatórios permanecem no frontend nesta etapa. Podem ser migrados gradualmente para serviços de relatório após testes comparativos.
6. **Integração do frontend:** o `index.html` ainda chama Supabase diretamente. Este backend é uma camada nova e ainda não substitui essas chamadas. A migração do frontend deve ocorrer em etapa separada, endpoint por endpoint.

## Executar localmente

Requer Node.js 20 ou superior.

```bash
cd backend
npm install
cp .env.example .env
npm run dev
```

Teste de saúde: `GET http://localhost:3000/health` ou `GET http://localhost:3000/api/v1/health`.

Testes unitários: `npm test`.

As rotas de negócio exigem token Bearer e retornam 503 enquanto o provedor institucional e o adaptador de banco não forem conectados. Não existe usuário padrão, senha fictícia ou banco em memória.

## Endpoints previstos

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/api/v1/health` | Estado básico da API |
| GET/POST | `/api/v1/processos` | Listar e cadastrar processos |
| GET/PUT/DELETE | `/api/v1/processos/:id` | Consultar, atualizar e excluir processo |
| GET | `/api/v1/tacs?processo_origem_id=...` | Listar TACs vinculados |
| POST | `/api/v1/tacs` | Cadastrar TAC |
| GET/PATCH/DELETE | `/api/v1/tacs/:id` | Consultar, atualizar e excluir TAC |
| GET/PUT | `/api/v1/configuracoes` | Consultar e salvar configurações |
| GET | `/api/v1/usuarios/me` | Perfil do usuário autenticado |
| GET/POST | `/api/v1/usuarios` | Listar/criar usuários (admin) |
| PATCH/DELETE | `/api/v1/usuarios/:id` | Atualizar/excluir usuário conforme permissão |

## Observações de segurança

- Não inserir credenciais em arquivos versionados.
- Não transportar a coluna legada `senha` em respostas da API.
- A integração definitiva deve armazenar hashes de senha se a autenticação for local; preferencialmente usar o provedor de identidade institucional homologado.
- Aplicar autorização também no banco (quando suportado), auditoria, rate limiting, política de backup e gestão de segredos antes da produção.
- A rota de saúde não testa conectividade com banco; informa explicitamente `database: not-configured`.
