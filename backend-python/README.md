# SEAP Backend — Django + DRF

Backend em Python separado do backend Node.js legado. A estrutura anterior foi mantida como referência durante a migração.

## Stack definida

- Python 3.10 ou superior.
- Django 5.2 LTS.
- Django REST Framework 3.18.
- `mssql-django` 2.0 para Microsoft SQL Server 2019.
- Persistência exclusivamente pelo Django ORM.

A documentação da Microsoft lista SQL Server 2019, Django 5.2 e CPython 3.10–3.14 entre as versões suportadas pelo `mssql-django` 2.0. Essa versão exige `mssql-python` 1.15+ como dependência, mesmo quando o driver padrão `pyodbc` é utilizado. A instalação depende da plataforma/arquitetura do ambiente de execução do DNIT; esse ponto deve ser validado quando a CGTI disponibilizar o runner.

## Estrutura implementada nesta etapa

- Modelos relacionais para processos de admissibilidade, acusados, vínculo processo-acusado, resultados individuais, analistas, distribuições, nota técnica, diligências, processos relacionados, TACs, histórico de status de TAC e auditoria.
- Campos legados de processos e TACs preservados no modelo, inclusive os campos de data/status legados.
- Resultados individualizados por acusado.
- Uma nota técnica por processo.
- Um único destinatário por diligência.
- Status operacionais de processo separados dos status de TAC.
- O histórico de status de TAC é append-only na API; o registro anterior não é sobrescrito.
- Exclusão de processo em cascata para dependentes, com snapshot de auditoria independente.
- Exclusão de TAC preserva as linhas de histórico, incluindo o identificador original do TAC.
- Distribuição registra o valor histórico de IPS: servidor = true; colaborador = false.
- Afastamento de analista gera alerta, sem bloquear a distribuição.
- Conclusão de processo fecha a distribuição ativa e exige resultado individual para cada acusado já vinculado.

## Endpoints iniciais

Prefixo: `/api/v1/`

- `GET /health/` — disponibilidade HTTP; não tenta conectar ao banco.
- `/processos/` — cadastro, consulta, atualização e exclusão controlada.
- `/acusados/` e `/processo-acusados/` — cadastro de pessoas e vínculos por processo.
- `/resultados-acusados/` — resultados individualizados.
- `/analistas/` e `/distribuicoes/` — cadastro e histórico de distribuição.
- `/notas-tecnicas/`, `/diligencias/` e `/processos-relacionados/`.
- `/tacs/` — fluxo de TAC.
- `/historico-status-tac/` — consulta por TAC, usuário e período.

Os endpoints de negócio exigem autenticação Django. Nesta etapa, a autenticação REST usa sessão; o contrato definitivo de autenticação para integração React/DNIT ainda precisa ser homologado.

## Instalação e testes

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
```

Testes das regras puras de prazo de TAC:

```bash
python -m unittest discover -s tests -v
```

Testes de API/modelos em SQLite temporário, sem SQL Server:

```bash
python manage.py test --settings=seap_backend.settings_test
```

A configuração de testes desabilita migrations da app `core` e usa SQLite em memória exclusivamente para testar regras e endpoints. Isso não substitui testes de compatibilidade com SQL Server 2019.

## Estado das migrations e banco

Os modelos ainda não foram convertidos em uma migration inicial versionada e nenhuma alteração foi aplicada a banco algum. Antes de gerar e aprovar a migration inicial, é necessário revisar a matriz de campos contra a estrutura de origem e validar os tipos no ambiente SQL Server de homologação.

Com as dependências instaladas, a próxima operação local será:

```bash
python manage.py makemigrations core
python manage.py migrate --plan
```

Não executar `migrate` contra ambiente compartilhado/produção sem revisão explícita do plano e aprovação da CGTI.

## Variáveis de ambiente

Copie `.env.example` para `.env` localmente. Em CI/CD, use variáveis protegidas do GitLab. Nunca versione credenciais.

## Pendências antes de produção

- Validar plataforma e arquitetura do runner com `mssql-django` 2.0.
- Receber host, instância, banco e credenciais SQL Server por variáveis protegidas do GitLab.
- Homologar autenticação, CORS e origem autorizada do frontend React.
- Gerar e revisar migrations.
- Completar endpoints de usuários, configurações e relatórios.
- Rodar testes de funcionamento e integração no SQL Server 2019 de homologação.
