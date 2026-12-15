# SEAP Backend — Django + DRF

Backend em Python separado do backend Node.js legado. A estrutura anterior foi mantida como referência durante a migração.

## Stack definida

- Python 3.10 ou superior.
- Django 5.2 LTS.
- Django REST Framework 3.18.
- `mssql-django` 2.0 para Microsoft SQL Server 2019.
- Persistência exclusivamente pelo Django ORM.

A versão 2.0 do `mssql-django` declara suporte ao SQL Server 2019 e Django 5.2. Ela requer `mssql-python` 1.15+; a instalação depende da plataforma/arquitetura do runner do DNIT. Validar esse ponto com a CGTI antes de fixar a imagem de execução. A precisão/escala definitiva do campo legado `prazo_meses` e a preservação da nulidade dos campos TAC devem ser confirmadas na matriz física completa antes da migration inicial. A coluna `processo_legado_id` tinha restrição `UNIQUE` na origem; o valor permanece preservado, mas a restrição ainda precisa de equivalência explícita no SQL Server, considerando o tratamento de múltiplos valores `NULL`.

## Estrutura implementada

- Modelos relacionais para processos de admissibilidade, acusados, vínculo processo-acusado, resultados individuais, analistas, distribuições, nota técnica, diligências, processos relacionados, TACs, histórico de status de TAC, perfil de usuário e auditoria.
- Campos legados de processos e TACs preservados no modelo, inclusive campos antigos de status e datas. A chave de `processos` é textual no modelo, compatível com o tipo da coluna de origem referenciada pelos TACs; novos identificadores também são gerados como texto.
- Resultados individualizados por acusado.
- Uma nota técnica por processo.
- Um único destinatário por diligência.
- Status operacionais de processo separados dos status de TAC.
- Histórico de status de TAC append-only pela API; o registro anterior não é sobrescrito.
- Exclusão de processo em cascata para dependentes, com snapshot de auditoria independente.
- Exclusão do vínculo processo-acusado apaga somente os dependentes daquele vínculo; o histórico de status dos TACs é preservado.
- Distribuição registra o valor histórico de IPS: servidor = true; colaborador = false.
- Afastamento de analista gera alerta, sem bloquear a distribuição.
- Conclusão de processo fecha a distribuição ativa e exige resultado individual para cada acusado já vinculado.

## Autenticação e usuários

- Login por usuário e senha usando autenticação de sessão nativa do Django.
- Endpoint para obter token CSRF; o login exige proteção CSRF.
- Perfil próprio do usuário com nome completo e indicador de troca obrigatória da senha.
- Senhas são tratadas pelo mecanismo nativo do Django; a API nunca devolve senha ou hash.
- Usuário criado pelo administrador recebe senha provisória e `deve_trocar_senha=true`.
- Enquanto a troca não ocorrer, endpoints de negócio ficam bloqueados; permanecem disponíveis apenas perfil, logout e troca de senha.
- O usuário pode atualizar seu próprio nome e e-mail.
- Administração de usuários é restrita a administradores; permite criar, consultar, editar e desativar. Não há exclusão física de usuário nesta etapa, para preservar o histórico.
- Não há política de expiração periódica de senha.

## Endpoints iniciais

Prefixo: `/api/v1/`

- `GET /health/` — disponibilidade HTTP; não tenta conectar ao banco.
- `GET /auth/csrf/`, `POST /auth/login/`, `POST /auth/logout/`, `GET/PATCH /auth/me/`, `POST /auth/change-password/`.
- `/usuarios/` — administração de usuários, sem exclusão física.
- `/processos/` — cadastro, consulta, atualização e exclusão controlada.
- `/acusados/` e `/processo-acusados/` — pessoas e vínculos por processo.
- `/resultados-acusados/` — resultados individualizados.
- `/analistas/` e `/distribuicoes/` — cadastro de analistas e histórico de distribuição.
- `/notas-tecnicas/`, `/diligencias/` e `/processos-relacionados/`.
- `/tacs/` — fluxo de TAC.
- `/historico-status-tac/` — consulta por TAC, usuário e período.

A autenticação usa sessão Django e `SessionAuthentication` do DRF. A integração React precisa enviar cookies e o cabeçalho CSRF conforme o contrato. A configuração de CORS/origem depende dos endereços que serão definidos no ambiente institucional.

## Instalação e testes

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
```

Para executar os mesmos testes no GitLab CI, o arquivo `.gitlab-ci.yml` desta pasta é um modelo de pipeline. Se o conteúdo de `backend-python` for copiado para a raiz do repositório `seap-backend`, copie também esse arquivo para a raiz do repositório. O pipeline executa compilação sintática, testes de domínio, verificação Django e testes de API com SQLite temporário; não executa deploy.

O arquivo `requirements-test.txt` contém apenas Django e DRF, pois a bateria de testes usa SQLite e não exige uma instância SQL Server. A instalação do driver SQL Server e os testes de conectividade serão uma etapa separada da homologação.

Testes das regras puras de prazo de TAC:

```bash
python -m unittest discover -s tests -v
```

Testes de API/modelos em SQLite temporário, sem SQL Server:

```bash
python manage.py test --settings=seap_backend.settings_test
```

A configuração de testes usa SQLite em memória exclusivamente para validar regras e endpoints. Isso não substitui testes de compatibilidade e funcionamento contra SQL Server 2019.

## Estado das migrations e do banco

Os modelos ainda não foram convertidos em uma migration inicial versionada e nenhuma alteração foi aplicada a banco algum. Antes de gerar e aprovar a migration inicial, revisar a matriz de campos contra a estrutura física completa da origem e validar tipos/constraints no ambiente SQL Server de homologação.

Com as dependências instaladas, a próxima operação local será:

```bash
python manage.py makemigrations core
python manage.py migrate --plan
```

Não executar `migrate` contra ambiente compartilhado ou produção sem revisão explícita do plano e aprovação da CGTI.

## Variáveis de ambiente

Copie `.env.example` para `.env` localmente. Em CI/CD, use variáveis protegidas do GitLab. Nunca versione credenciais.

## Pendências antes de produção

- Validar plataforma e arquitetura do runner com `mssql-django` 2.0.
- Receber host, instância, banco e credenciais SQL Server por variáveis protegidas do GitLab.
- Homologar autenticação, CSRF, CORS e origem autorizada do frontend React.
- Gerar e revisar migrations.
- Implementar configurações e relatórios no backend, conforme regras funcionais aprovadas.
- Rodar testes funcionais e integração no SQL Server 2019 de homologação.
- Integrar o frontend React gradualmente, preservando a interface original.
