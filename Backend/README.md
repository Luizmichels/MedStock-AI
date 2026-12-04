# MedStock-AI — Backend

API do MedStock-AI, construída com **FastAPI, SQLAlchemy e PostgreSQL**. Ela importa
e trata o histórico de consumo dos hospitais, classifica os itens pela curva ABC,
treina os modelos de previsão e entrega os dados do dashboard, as previsões e os
relatórios. A visão geral do projeto está no [README da raiz](../README.md) e a
documentação completa no [RFC](../RFC/RFC_MedStock_AI.pdf).

## Stack

- **FastAPI**, **Uvicorn** e **Pydantic**
- **SQLAlchemy** com **PostgreSQL 16** e **Alembic** para as migrações
- **python-jose** (JWT) e **bcrypt** para autenticação e senhas
- **Pandas** e **NumPy** no pipeline de dados
- **Statsmodels** (ARIMA e Holt-Winters) e **LightGBM** (Random Forest e Gradient Boosting) nos modelos de previsão
- **ReportLab** e **openpyxl** nos relatórios em PDF e Excel
- **pytest** e **pytest-cov** nos testes

## Rotas

Todas as rotas, com exemplos, estão no Swagger, em `http://localhost:8000/docs`
(produção em https://api.medstock.com.br/docs).

| Área | Prefixo | Principais rotas |
|---|---|---|
| Autenticação | `/auth` | `login`, `definir-senha`, `esqueci-senha`, `redefinir-senha`, `reenviar-ativacao` |
| Hospitais e acesso | `/empresas` | solicitação pública de acesso (com limite de envios), aprovação, edição e desativação de hospitais pelo Super Admin |
| Usuários | `/usuarios` | conta do próprio usuário (`/me`) e gestão dos usuários do hospital pelo Administrador |
| Importação | `/importacoes` | `upload` de CSV ou Excel, nos modos incremental e completo e processado em segundo plano, e histórico |
| Integração | `/integracoes` | chave de integração do hospital (gerar, consultar e revogar), envio de consumos pelo ERP com o cabeçalho `X-API-Key` e status do envio |
| Consultas | `/itens`, `/consumos` | itens, consumos e série de um item, com paginação |
| Dashboard | `/dashboard` | `resumo`, `opcoes-filtro`, `consumo-mensal`, `consumo-por-setor`, `classificacao-abc`, `previsao-proximo-mes`, `cobertura-previsao`, `abc-xyz` e `top-itens` |
| Previsões | `/previsoes` | `treinar`, `status-treino`, `modelos` e reativação de um modelo, `resumo`, `mensal/{item_id}` e `itens-omitidos` |
| Exportação | `/exportacoes` | `previsoes` e `consumo`, com `formato=pdf` ou `formato=xlsx` |
| Sistema | `/health` | verificação de saúde (GET e HEAD), usada pelo Docker e pelo monitor externo |

As rotas `previsoes/diaria/*` e `previsoes/analise-intermitencia` são de um
protótipo de previsão diária que não é usado pelas telas.

## Módulo de previsão

O pipeline fica em [app/services/ml](app/services/ml).

- **Séries mensais por item** ([treinamento.py](app/services/ml/treinamento.py)), com os meses sem consumo preenchidos com zero e estendidas até o último mês com dados do hospital.
- **Elegibilidade** ([elegibilidade.py](app/services/ml/elegibilidade.py)). Itens com menos de 3 meses de histórico ficam fora do treino e são listados em `/previsoes/itens-omitidos`.
- **Cinco algoritmos** ([estimadores.py](app/services/ml/estimadores.py)), cada um com um histórico mínimo. Média Móvel Simples a partir de 3 meses, Random Forest e Gradient Boosting a partir de 13, ARIMA e Holt-Winters a partir de 24.
- **Validação walk-forward** ([validacao.py](app/services/ml/validacao.py)), com 3 dobras de 3 meses e treino expansivo, sem vazamento temporal. São calculados MAE, RMSE e MAPE ([metrics.py](app/services/ml/metrics.py)).
- **Seleção por item.** Cada item recebe o algoritmo de **menor MAE** na validação. A escolha, as métricas e os valores previstos na validação ficam no modelo treinado.
- **Geração das previsões** ([predicao.py](app/services/ml/predicao.py)) dos próximos 3 meses, de forma recursiva, com faixa de ±20%.
- O treino roda em segundo plano (`BackgroundTasks`), fora da requisição, e o LightGBM usa um núcleo (`ML_THREADS`), para não disputar a CPU com a API.

## Pré-requisitos

- [Docker Desktop](https://www.docker.com/products/docker-desktop/), a forma recomendada de rodar o projeto
- Python 3.14, só para rodar ou testar sem Docker

## Configuração (`.env`)

Copie o [.env.example](.env.example) para `.env`, dentro de `Backend/`, e preencha as variáveis.

| Variável | Descrição |
|---|---|
| `DATABASE_URL` | Conexão do PostgreSQL, por exemplo `postgresql+psycopg://postgres:SENHA@localhost:5432/medstock` |
| `POSTGRES_PASSWORD` | Senha do usuário `postgres`, usada pelo `docker-compose.yml` para subir o banco. Deve ser a mesma da `DATABASE_URL` |
| `SECRET_KEY` | Chave que assina os tokens JWT |
| `SUPER_ADMIN_EMAIL` e `SUPER_ADMIN_SENHA` | Conta do Super Admin, criada no primeiro start |
| `EMAIL_REMETENTE` e `SENHA_EMAIL` | Conta que envia os e-mails. No Gmail, use uma [senha de app](https://myaccount.google.com/apppasswords) |
| `SMTP_HOST` e `SMTP_PORT` | Servidor SMTP (padrão `smtp.gmail.com` e `587`) |
| `AMBIENTE` | `desenvolvimento` (padrão) ou `producao`. Em produção, os logs saem em JSON, as mensagens de erro do banco omitem os valores e o CORS aceita só o front-end |
| `FRONTEND_URL` | Endereço do front-end, usado nos links dos e-mails e no CORS (padrão `http://localhost:3000`) |
| `CORS_ORIGINS_EXTRAS` | Origens extras liberadas no CORS, separadas por vírgula |
| `UPLOAD_MAX_MB` | Tamanho máximo do arquivo importado (padrão `50`) |
| `ML_THREADS` | Núcleos que o treino pode usar (padrão `1`) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Validade da sessão (padrão `60`) |
| `DEFINIR_SENHA_TOKEN_EXPIRE_MINUTES` | Validade dos links de definição e de recuperação de senha (padrão `2880`, ou 48 horas) |
| `TEST_DATABASE_URL` | Opcional. Banco usado pelos testes. Sem ele, os testes usam SQLite em memória |

O `.env` nunca deve ser commitado, e já está no `.gitignore`.

## Rodando com Docker

Com o Docker Desktop aberto e o `.env` preenchido:

```bash
docker compose up --build -d
```

Sobem três serviços.

- **`db`**, o PostgreSQL 16, com os dados num volume (`postgres_data`).
- **`api`**, na porta `8000`. No start, o container aplica as migrações (`alembic upgrade head`) e sobe o Uvicorn.
- **`proxy`**, o Caddy, nas portas 80 e 443.

No primeiro start, a aplicação cria a conta do Super Admin. Para conferir se subiu:

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

| Comando | Efeito |
|---|---|
| `docker compose up -d` | Sobe os serviços sem refazer a imagem |
| `docker compose up --build -d` | Refaz a imagem da API e sobe. Use depois de mudar o `requirements.txt` ou o `Dockerfile` |
| `docker compose logs -f api` | Acompanha os logs da API |
| `docker compose down` | Para os containers e mantém os dados |
| `docker compose down -v` | Para os containers **e apaga os dados do banco** |

## Migrações (Alembic)

A estrutura do banco é versionada na pasta [alembic](alembic). No Docker, as
migrações são aplicadas no start da API. Fora dele:

```bash
alembic upgrade head                              # aplica as migrações
alembic revision --autogenerate -m "descricao"    # gera uma migração a partir dos modelos
```

O Alembic usa a `DATABASE_URL` do `.env`, ou a `ALEMBIC_DATABASE_URL`, se ela existir.

## Rodando sem Docker

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Nesse caso, a `DATABASE_URL` deve apontar para um PostgreSQL acessível em `localhost`.

## Testes

```bash
pytest                    # todos os testes, com cobertura
pytest -m "not lento"     # pula os testes que treinam modelos de verdade
```

- São **374 testes**, com **95% de cobertura**. O `pytest.ini` exige no mínimo 75%, e o relatório HTML fica em `htmlcov/`.
- Por padrão, os testes usam **SQLite em memória** e não dependem de serviços externos. O envio de e-mail é simulado.
- Os testes que treinam LightGBM e Statsmodels de verdade são marcados com `@pytest.mark.lento`. A orquestração do treino é testada com um estimador falso, o que mantém a suíte rápida.
- Para rodar contra um PostgreSQL real, defina `TEST_DATABASE_URL`.

A suíte cobre o pipeline de importação, a API de integração, a classificação ABC e
XYZ, a autenticação e as regras de acesso, as consultas, o módulo de previsão, o
dashboard, a exportação e os logs.

## Integração contínua

O fluxo [ci.yml](../.github/workflows/ci.yml) roda a cada pull request para a `dev`
e a cada atualização da `dev` e da `main`. Ele executa os testes com cobertura,
aplica e confere as migrações num PostgreSQL real e envia a cobertura ao
SonarQube Cloud. A cada merge na `main`, o fluxo [cd.yml](../.github/workflows/cd.yml)
publica a imagem da API no GitHub Container Registry, e o servidor a aplica
sozinho.
