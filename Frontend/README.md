# MedStock-AI — Frontend

Interface web do MedStock-AI, em **Next.js 14 (App Router), React, TypeScript e
Tailwind CSS**. A visão geral do projeto está no [README da raiz](../README.md) e
a documentação completa no [RFC](../RFC/RFC_MedStock_AI.pdf).

## Telas

| Rota | Tela | Perfil |
|---|---|---|
| `/login` | Login, solicitação de acesso e "Esqueceu a senha?" | Público |
| `/definir-senha` e `/redefinir-senha` | Definição e recuperação de senha pelos links enviados por e-mail | Público |
| `/dashboard` | Indicadores, consumo mensal, consumo por setor e curva ABC, com filtros | Usuário e Administrador |
| `/previsoes` | Tabela de previsões dos próximos 3 meses, gráfico por material, "Comparar com o real" e treino dos modelos (Administrador) | Usuário e Administrador |
| `/exportar` | Relatórios de previsões e de consumo em PDF e Excel | Usuário e Administrador |
| `/importar` | Importação de CSV ou Excel, histórico de importações e chave da API de integração | Administrador |
| `/usuarios` | Gestão dos usuários do hospital | Administrador |
| `/hospitais` | Gestão de hospitais e solicitações de acesso | Super Admin |
| `/configuracoes` | Nome, e-mail e senha da própria conta | Todos |

A raiz (`/`) redireciona para o Dashboard. O menu mostra só as telas do perfil
logado, e as telas restritas exibem um aviso quando abertas por outro perfil. A
permissão de verdade é sempre conferida pela API.

## Requisitos

- Node.js 20, a mesma versão do CI e da imagem de produção
- A API rodando, por padrão em `http://localhost:8000` (veja o [README do backend](../Backend/README.md))

## Configuração

```bash
cp .env.local.example .env.local
npm install
```

| Variável | Descrição |
|---|---|
| `NEXT_PUBLIC_API_URL` | Endereço da API (padrão `http://localhost:8000`) |
| `NEXT_PUBLIC_UPLOAD_MAX_MB` | Tamanho máximo do arquivo de importação, igual ao `UPLOAD_MAX_MB` da API (padrão `50`) |

As variáveis `NEXT_PUBLIC_*` são embutidas no JavaScript durante o build. Em
produção, elas são definidas no momento de gerar a imagem.

## Desenvolvimento

```bash
npm run dev
```

O sistema fica em http://localhost:3000. Fora de produção, a API aceita chamadas
de qualquer porta do `localhost`.

## Scripts

| Script | O que faz |
|---|---|
| `npm run dev` | Servidor de desenvolvimento |
| `npm run build` | Build de produção (saída `standalone`, usada pela imagem Docker) |
| `npm run start` | Sobe o build de produção |
| `npm run lint` | Lint com ESLint e as regras do Next |
| `npm test` | Roda os testes uma vez |
| `npm run test:watch` | Roda os testes a cada alteração |
| `npm run test:coverage` | Roda os testes com cobertura (relatório em `coverage/`) |

## Testes

São **181 testes**, escritos com **Vitest** e **Testing Library**, que cobrem as
funções de apoio (`lib/`), a comunicação com a API, os componentes e as páginas
públicas, de login, de exportação e de integração. A cobertura é de cerca de 37%
das linhas, e o [vitest.config.mts](vitest.config.mts) exige no mínimo 25%.

O CI roda o lint, a checagem de tipos (`tsc --noEmit`), os testes com cobertura e
o build a cada pull request, e envia a cobertura ao SonarQube Cloud.

## Estrutura

```
src/
  app/
    (app)/          Telas logadas, com o menu lateral (layout.tsx)
    login/          Login, solicitação de acesso e recuperação de senha
    definir-senha/  Definição de senha pelo link do e-mail
    redefinir-senha/
    icon.svg        Ícone da aba (e apple-icon.png)
  components/       Componentes reutilizáveis (menu, filtros, modal, integração)
  lib/
    api.ts          Cliente da API, com os tipos de cada rota e o token JWT
    auth.tsx        Sessão do usuário logado
    erros.ts        Mensagens de erro da API para o usuário
    formato.ts      Formatação de números, datas e moeda em pt-BR
    validacao.ts    Validações dos formulários
  test/             Configuração e utilitários dos testes
```

## Produção

O [Dockerfile](Dockerfile) gera a imagem com Node 20 em três etapas
(dependências, build e execução). A cada merge na `main`, o CD publica a imagem
no GitHub Container Registry, e o servidor a aplica sozinho. Em produção, o
sistema fica em https://app.medstock.com.br.
