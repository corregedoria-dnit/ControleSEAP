# SEAP Backend — Django + DRF

Base inicial do backend Python, separada do backend Node.js legado para permitir a migração sem apagar a referência anterior.

## Stack proposta

- Python 3.10+
- Django 5.2 LTS
- Django REST Framework 3.18
- `mssql-django` 2.0 para SQL Server 2019

A matriz oficial de `mssql-django` 2.0 inclui SQL Server 2019, Django 5.2–6.1 e Python 3.10–3.14. A versão 2.0 exige `mssql-python` 1.15+ mesmo quando se seleciona `pyodbc`; por isso, a plataforma/arquitetura do runner GitLab deve ser confirmada antes de congelar a imagem de execução.

## Instalação local

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
```

Copie `.env.example` para `.env` e configure as variáveis. Não inclua credenciais reais no Git.

## Testes sem SQL Server

As regras puras de prazo podem ser testadas sem Django nem instância SQL:

```bash
python -m unittest discover -s tests -v
```

A configuração `seap_backend.settings_test` usa SQLite em memória exclusivamente para testes de API e não representa o banco-alvo. Quando Django estiver instalado:

```bash
python manage.py test --settings=seap_backend.settings_test
```

## Verificação HTTP

```bash
python manage.py runserver
```

Endpoint público de saúde: `GET /api/v1/health/`. Esse endpoint verifica apenas a disponibilidade HTTP; não confirma conectividade com SQL Server.

## Pendências antes de produção

- Confirmar Linux/Windows, arquitetura e versão Python do runner/ambiente DNIT para validar `mssql-django` 2.0 e seus drivers.
- Receber os parâmetros de conexão SQL Server via variáveis protegidas do GitLab quando a instância for disponibilizada.
- Definir autenticação institucional e origem autorizada do frontend React.
- Modelar os dados conforme inventário aprovado, sem descartar nem renomear campos legados sem decisão.
- Implementar endpoints de processos, acusados, resultados, distribuição, TACs, histórico, usuários, configurações e relatórios.
- Adicionar testes de integração contra SQL Server 2019 na homologação.

Nenhum modelo definitivo de banco foi criado nesta etapa. A camada de domínio contém apenas as regras já aprovadas para status e cálculo de prazo dos TACs.
