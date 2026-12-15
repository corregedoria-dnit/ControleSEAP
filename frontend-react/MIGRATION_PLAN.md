# SEAP Frontend — migração gradual para React.js

## Objetivo

Converter o frontend atual para React.js sem redesenhar o sistema. A referência de comportamento e aparência é o `index.html` legado, que deve permanecer preservado durante a migração.

## Inventário técnico já identificado

- Interface atual concentrada em um único `index.html` (aprox. 300 KB e 3.730 linhas na auditoria anterior).
- Aproximadamente 295 IDs HTML e 177 funções JavaScript identificados na auditoria anterior.
- Dependências atuais: Tailwind via CDN, Lucide, Inputmask, SheetJS/XLSX e Supabase JS.
- Telas/áreas: autenticação, dashboard, processos, cadastro/edição, TACs, relatórios, configurações e usuários.
- Relatórios: geral, distribuição por analista, prescrição, TACs, status, tempo de tramitação e relatório gerencial mensal.
- Funções complementares: impressão, exportação Word/Excel e backup JSON local.

## Regras de migração

1. Não redesenhar telas nem alterar cores, tipografia, espaçamentos, navegação, componentes visuais ou organização.
2. Manter o `index.html` original como referência e fallback até a validação funcional e visual da tela equivalente em React.
3. Extrair componentes com base nas seções reais do HTML, sem inventar uma nova navegação.
4. Preservar IDs e contratos DOM enquanto houver código legado dependente deles; removê-los apenas após substituição e teste da função correspondente.
5. Substituir chamadas Supabase por um cliente HTTP centralizado para a API Django, funcionalidade por funcionalidade.
6. Migrar autenticação, processos, TACs, configurações, usuários e relatórios em etapas independentes.
7. Preservar regras de cálculo, filtros, ordenações, exportações e impressão; comparar resultados antigos e novos com dados de teste.
8. Não colocar credenciais, tokens ou segredos no código React.

## Componentização-alvo (a validar contra o HTML real)

- `App`: composição da aplicação e controle de sessão.
- `pages/LoginPage`: autenticação.
- `pages/DashboardPage`: indicadores e resumo.
- `pages/ProcessosPage`: listagem, filtros e operações de processos.
- `pages/ProcessoFormPage`: cadastro e edição.
- `pages/TacsPage` e `components/tac/TacForm`: gestão de TACs.
- `pages/RelatoriosPage`: relatórios e exportações.
- `pages/ConfiguracoesPage`: parâmetros do sistema.
- `pages/UsuariosPage`: administração de usuários.
- `services/apiClient`: comunicação com Django REST Framework.
- `services/authService`: sessão e autenticação, conforme contrato aprovado do backend.

Essa estrutura é uma hipótese de organização do código, não autorização para alterar a navegação ou a disposição visual atual.

## Critérios de teste de funcionamento

- Login, logout, sessão e primeiro acesso com troca de senha.
- Listagem, consulta, cadastro, edição e exclusão controlada de processos.
- Acusados PF/PJ, resultados individuais e alerta de outros processos do mesmo acusado.
- Distribuição, mudança de status, nota técnica e diligências.
- Cadastro, atualização, histórico de status e cálculo de prazo dos TACs.
- Relatórios sintético/analítico e totais por unidade de contagem.
- Configurações, usuários e permissões administrativas.
- Impressão, exportações e backup JSON.
- Testes de regressão visual por tela, comparando com o frontend original.

## Situação

Somente inventário e plano de migração. Nenhum componente React funcional foi criado nesta etapa, para evitar publicar uma tela provisória diferente do sistema existente.
