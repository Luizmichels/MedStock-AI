# MedStock-AI

[![CI](https://github.com/Luizmichels/MedStock-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Luizmichels/MedStock-AI/actions/workflows/ci.yml)

Sistema web de **previsão de consumo de insumos hospitalares**. O hospital importa
o histórico de consumo de materiais e medicamentos, e o sistema trata os dados,
classifica os itens pela curva ABC e prevê o consumo dos próximos 3 meses de cada
item com modelos estatísticos e de Machine Learning.

Trabalho de Conclusão de Curso de Engenharia de Software da Católica SC, de
André Luiz Michels da Silva, com orientação de Diogo Vinícius Winck.

## Acesso rápido

| O quê | Onde |
|---|---|
| Sistema em produção | https://app.medstock.com.br |
| Documentação da API (Swagger) | https://api.medstock.com.br/docs |
| Documentação completa do projeto (RFC) | [RFC/RFC_MedStock_AI.pdf](RFC/RFC_MedStock_AI.pdf) |
| Diagramas C4, DER, casos de uso e atividades | [RFC/Diagramas_C4](RFC/Diagramas_C4) e [RFC/Diagramas](RFC/Diagramas), em PlantUML |

## O que o sistema faz

- **Importação de dados** por arquivo CSV ou Excel, nos modos incremental e
  completo, ou por uma **API de integração** com chave, para o sistema do
  hospital (ERP) enviar o consumo sozinho.
- **Validação e tratamento** automáticos, com descarte das linhas inválidas uma a
  uma e agregação mensal por item e setor.
- **Dashboard** com indicadores do período, consumo mensal, consumo por setor e
  curva ABC, com filtros por período, setor e material.
- **Previsão de consumo** dos próximos 3 meses para cada item, com faixa de mínimo
  e máximo e a comparação entre o que o modelo previu e o consumo realizado.
- **Relatórios** de previsões e de consumo em PDF e Excel.
- **Gestão de acesso** com três perfis (Super Admin, Administrador e Usuário),
  isolamento total dos dados entre hospitais, solicitação pública de acesso e
  definição e recuperação de senha por e-mail.

## Como a previsão funciona

O consumo de cada item vira uma série mensal, com os meses sem consumo
preenchidos com zero. Cinco algoritmos são avaliados por **validação
walk-forward** (3 dobras de 3 meses, sem vazamento temporal), e cada item recebe
o algoritmo de **menor MAE** para ele.

| Algoritmo | Biblioteca | Histórico mínimo |
|---|---|---|
| Média Móvel Simples (baseline) | NumPy | 3 meses |
| Random Forest | LightGBM | 13 meses |
| Gradient Boosting | LightGBM | 13 meses |
| ARIMA | Statsmodels | 24 meses |
| Holt-Winters | Statsmodels | 24 meses |

Itens com menos de 3 meses de histórico não são previstos. O código está em
[Backend/app/services/ml](Backend/app/services/ml), e a seção 5.5 do RFC explica
cada decisão.

## Arquitetura

![Diagrama de containers C4](RFC/Imagens/c4/C4_Containers.png)

Em produção, tudo roda em containers Docker numa instância Amazon EC2. O acesso
chega por HTTPS à Cloudflare, que o encaminha por um túnel ao proxy Caddy, sem
nenhuma porta de entrada aberta no servidor. A API executa o treinamento em
segundo plano, e os logs vão para o Amazon CloudWatch.

## Stack

| Camada | Tecnologias |
|---|---|
| Front-end | Next.js 14, React, TypeScript, Tailwind CSS |
| Back-end | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Dados e ML | Pandas, NumPy, Statsmodels, LightGBM |
| Banco | PostgreSQL 16 |
| Relatórios | ReportLab (PDF) e openpyxl (Excel) |
| Infraestrutura | Docker, Amazon EC2, Amazon CloudWatch, Cloudflare Tunnel, Caddy |
| CI/CD e qualidade | GitHub Actions, GitHub Container Registry, SonarQube Cloud, pytest, Vitest |

## Estrutura do repositório

```
Backend/                 API FastAPI, pipeline de dados, modelos de ML e testes
Frontend/                Aplicação web em Next.js e testes
RFC/                     Documentação do projeto (RFC em LaTeX e PDF) e diagramas
deploy/                  Scripts de atualização e backup e configuração do proxy
docker-compose.prod.yml  Composição dos containers de produção
.github/workflows/       Integração contínua (ci.yml) e entrega contínua (cd.yml)
```

## Rodando localmente

Pré-requisitos são o Docker Desktop e o Node.js 20.

**1. Back-end e banco**

```bash
cd Backend
cp .env.example .env     # preencha as variáveis, descritas no Backend/README.md
docker compose up --build -d
```

A API fica em http://localhost:8000 (Swagger em http://localhost:8000/docs). No
primeiro start, a aplicação cria as tabelas e a conta do Super Admin a partir de
`SUPER_ADMIN_EMAIL` e `SUPER_ADMIN_SENHA`.

**2. Front-end**

```bash
cd Frontend
cp .env.local.example .env.local
npm install
npm run dev
```

O sistema fica em http://localhost:3000.

Mais detalhes em [Backend/README.md](Backend/README.md) e
[Frontend/README.md](Frontend/README.md).

## Testes e qualidade

```bash
cd Backend && pytest          # 374 testes, cobertura mínima de 75% (atual de 95%)
cd Frontend && npm test       # 181 testes com Vitest e Testing Library
```

A cada pull request, o GitHub Actions roda os testes dos dois projetos, o lint, a
checagem de tipos e o build do front-end, valida as migrações num PostgreSQL real
e envia a análise ao SonarQube Cloud.

## Implantação

A cada merge na `main`, o fluxo de entrega contínua publica as imagens da API e
do front-end no GitHub Container Registry. No servidor, o script
[deploy/atualizar.sh](deploy/atualizar.sh), agendado a cada 5 minutos, faz o
backup do banco, troca os containers, confere a saúde de cada um e volta à versão
anterior se algo falhar. O passo a passo está na seção 7 do RFC.
