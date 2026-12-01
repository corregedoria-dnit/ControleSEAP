# Preparação para GitLab DNIT — ControleSEAP

## Escopo e base

- Repositório: `corregedoria-dnit/ControleSEAP`
- Branch-base adotada: `main`
- Commit de referência: `5306ed6081b1b8f0f944a091dfbe35a82fdfa48d`
- Esta preparação não altera o código funcional nem executa scripts de banco.

A branch `feature/cadastro-multiplos-tacs` está divergente de `main`. Esta preparação parte deliberadamente de `main`, sem mesclar os commits exclusivos da branch de feature.

## Estrutura encontrada em main

```text
/
├── README.md
├── index.html
├── database/
│   └── migrations/
│       ├── 001_create_tacs.sql
│       ├── 002_migrate_legacy_tacs.sql
│       ├── 003_add_tac_proposal_and_publication_dates.sql
│       └── 004_add_tac_prazo_meses.sql
└── features/
    └── copilot/
        └── plans/
            └── diligencias.html
```

## Situação técnica identificada

- A aplicação está concentrada em `index.html`, com HTML, CSS e JavaScript no mesmo arquivo.
- O navegador acessa o Supabase diretamente. O código contém configuração de ambientes, autenticação e operações de dados; portanto, ainda não está desacoplado do provedor atual.
- Bibliotecas são carregadas por CDN. A política de saída de rede do ambiente DNIT deverá ser confirmada.
- Não foram encontrados `.gitlab-ci.yml`, Dockerfile, backend/API, gerenciador de dependências, testes automatizados ou configuração de servidor web neste repositório.
- O diretório `features/copilot/plans/diligencias.html` não apareceu como referência textual na busca do `index.html`; mantê-lo como arquivo opcional até confirmar se é acessado por outra rota ou ferramenta.

## Destino dos arquivos no GitLab

| Arquivo no GitHub | Caminho no projeto GitLab | Tratamento |
|---|---|---|
| `index.html` | `/index.html` | Código principal; homologação funcional depende da troca do acesso direto ao Supabase pela API institucional. |
| `README.md` | `/README.md` | Levar e atualizar com instruções de execução, arquitetura e variáveis após a definição do ambiente. |
| `features/copilot/plans/diligencias.html` | `/features/copilot/plans/diligencias.html` | Incluir somente se a funcionalidade for confirmada como utilizada. |
| `database/migrations/001_create_tacs.sql` a `004_add_tac_prazo_meses.sql` | `/database/migrations/` | Referência histórica/revisão; não executar na esteira nem aplicar no banco DNIT sem validação do DDL pelo responsável pelo banco. |

## Banco de dados e integração



**Conferência do prazo TAC:** o código de `main` calcula a data limite e o prazo em meses com base em `data_publicacao`. O comentário da migration `004_add_tac_prazo_meses.sql` estava divergente (mencionava `data_assinatura`) e foi alinhado nesta branch de preparação para `data_publicacao`. Isso corrige apenas o comentário SQL; não converte essa migration em script aprovado para o banco DNIT.

O banco será provisionado pelo aplicativo institucional próprio. Por isso, os scripts atuais em `database/migrations/` não devem ser tratados como comandos automáticos de criação ou migração do banco DNIT. Eles foram escritos para PostgreSQL e referenciam o esquema `public`, inclusive a tabela legada `processos`.

Antes de homologar operações reais, é necessário receber:
1. Contrato da API institucional: URL-base, rotas, métodos, payloads e formatos de resposta.
2. Modelo de autenticação/autorização e forma de obtenção da identidade do usuário.
3. DDL ou dicionário de dados aprovado pelo responsável pelo aplicativo de banco.
4. Política de ambientes, CORS, certificados, segredos e conectividade.

Não inserir URLs de banco, tokens, senhas ou chaves de serviço no repositório. A integração deverá passar pelo backend/API institucional, e não conectar o navegador diretamente ao banco.

## Esteira e implantação

A esteira definitiva ainda não foi criada neste repositório. A configuração anterior de backend FastAPI não pode ser copiada para este código monolítico: este repositório não contém `src/`, `tests/`, `requirements-dev.lock` ou Dockerfile de backend.

A definição de `.gitlab-ci.yml`, imagem, servidor web e implantação deve ocorrer depois de confirmados:
- se o frontend continuará sendo HTML estático ou será reorganizado;
- o serviço/API institucional que substituirá o Supabase;
- a estratégia DNIT para publicação de imagens e execução dos containers;
- runners, registry, scanner e regras de promoção entre homologação e produção.

## Regra de homologação

O código atual pode ser espelhado no GitLab como fonte para análise, mas não deve ser considerado pronto para homologação ponta a ponta nem para produção enquanto persistir a dependência direta do Supabase. Nenhum script SQL deve ser executado automaticamente.
