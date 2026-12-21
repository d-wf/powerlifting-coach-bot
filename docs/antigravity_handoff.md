# Contexto do Projeto — Powerlifting Coach Bot

Use este documento como contexto inicial para continuar o desenvolvimento do repositório **`powerlifting-coach-bot`**.

---

## 1. Visão Geral e Objetivo
Assistente especializado em **powerlifting** (agachamento, supino e levantamento terra) que combina:
- **RAG (Retrieval-Augmented Generation)** sobre uma base local de PDFs/livros técnicos de treinamento.
- **Agente com *Tool Calling*** para cálculos determinísticos (1RM multi-fórmula e cargas percentuais) e busca semântica nos documentos.
- **Citações obrigatórias** indicando o arquivo PDF e a página exata dos trechos recuperados.

---

## 2. Stack e Arquitetura Atual
- **Linguagem / Ambiente:** Python (`.venv` no Windows, PowerShell).
- **Provedor LLM:** Azure OpenAI / Microsoft Foundry (`foundryAI-proj`).
  - **Chat / Agente:** `gpt-4.1-mini` (`AZURE_OPENAI_DEPLOYMENT`)
  - **Embeddings semânticos:** `text-embedding-3-small` (`AZURE_OPENAI_EMBEDDING_DEPLOYMENT`)
  - **API Version:** `2024-10-21`
- **Vector Store:** ChromaDB local persistido em `data/chroma/` (coleção `powerlifting_docs`, **6.290 chunks** indexados com espaço cosseno).
- **Base Documental:** PDFs locais em `data/raw/` (ignorados no Git).

### Variáveis de Ambiente (`.env` na raiz do projeto)
```env
LLM_PROVIDER=azure
AZURE_OPENAI_ENDPOINT=https://seu-endpoint.services.ai.azure.com/
AZURE_OPENAI_API_KEY=sua_chave_aqui
AZURE_OPENAI_DEPLOYMENT=gpt-4.1-mini
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small
AZURE_OPENAI_API_VERSION=2024-10-21

LLM_TEMPERATURE=0.2
LLM_MAX_TOKENS=800
LLM_TIMEOUT_SECONDS=30
LLM_MAX_RETRIES=3
```
*(Nota de segurança: caso a chave antiga tenha sido exposta em capturas de tela durante os testes, recomenda-se rotacioná-la no Microsoft Foundry.)*

---

## 3. Estrutura de Arquivos Principais
- `src/rag_ingest.py` — Extração de texto e metadados (`source_file`, `page`, `folder`, `relative_path`) de PDFs em `data/raw/`.
- `src/rag_chunking.py` — Chunking estratégico dos documentos (gerou 6.290 chunks, média ~714 chars).
- `src/rag_index.py` — Indexação no ChromaDB usando `AzureEmbeddingFunction` (`text-embedding-3-small`, lotes de 100).
- `src/rag_retriever.py` — Busca vetorial por similaridade semântica com suporte a filtro opcional por `folder` (`where={"folder": folder}`).
- `src/rag_coach.py` — Pipeline RAG (`answer_with_rag`) que sintetiza respostas citando fonte e página.
- `src/coach_tools.py` — Ferramentas determinísticas e de consulta:
  - `estimate_1rm(weight, reps)` — Cálculo multi-fórmula de 1RM (Epley, Brzycki, Lombardi, etc.) + média.
  - `working_weight_from_1rm(one_rm, percentage)` — Cálculo da carga de trabalho.
  - `search_training_docs(query, top_k, folder)` — Consulta ao índice ChromaDB.
- `src/coach_agent.py` — Loop de *Tool Calling* (`run_coach_agent`) com `gpt-4.1-mini`, registro de ferramentas (`TOOL_DEFINITIONS` / `TOOL_REGISTRY`), histórico por `session_id`/`history` e logs estruturados.
- `config/settings.py` — Configurações centralizadas via `.env` (`api_host`, `api_port`, `cors_origins` e parâmetros de LLM).
- `src/api.py` — API FastAPI + Swagger (`/health`, `/ask`, `/calc/1rm`, `/calc/working-weight`) com validação Pydantic, `CORSMiddleware` configurável e logs estruturados de latência/erros.
- `src/rag_eval.py` — Script de avaliação objetiva do RAG (`DEFAULT_EVAL_CASES`), gera relatório em `data/eval_m03_rag.json`.
- `tests/test_m01.py`, `tests/test_m02.py`, `tests/test_m03.py`, `tests/test_m04.py` — Suíte de testes unitários e de endpoints com `pytest`.
- `docs/m02_rag.md`, `docs/m03_agents_eval.md`, `docs/m04_api.md`, `docs/m05_frontend.md` — Documentações dos módulos concluídos.
- `docs/postman_collection.json` — Coleção Postman com exemplos para todos os endpoints da API.
- `Dockerfile`, `.dockerignore`, `frontend/Dockerfile`, `frontend/.dockerignore`, `docker-compose.yml` — Empacotamento e orquestração (Redis + API + Frontend).
- `frontend/` — Frontend Web **PowerCoach Pro** em React + Vite + TypeScript + Tailwind CSS (`src/api.ts`, `ChatPanel.tsx`, `CalculatorsPanel.tsx`, `App.tsx`, `App.test.tsx`, `.env.example`) com testes Vitest.
- `README.md` — Documentação principal atualizada até o Módulo 05.

---

## 4. Progresso Concluído (Módulos 01 a 05)

### Módulo 01 — LLM Core (Concluído)
- [x] Setup do projeto, `.env` e cliente resiliente com retries/timeout.
- [x] Laboratório de parâmetros, contagem de tokens e prompt engineering estruturado.
- [x] Saída estruturada (*Structured Outputs* / JSON Schema).
- [x] Memória de curto prazo na CLI e comparativo de roteamento/provedor.
- [x] Checkpoint: `README.md` e `tests/test_m01.py`.

### Módulo 02 — RAG Pipeline (Concluído)
- [x] Dependências instaladas (`pypdf`, `chromadb`, `langchain-text-splitters`) e `data/raw/` no `.gitignore`.
- [x] Ingestão (`src/rag_ingest.py`) e chunking (`src/rag_chunking.py` — 6.290 chunks).
- [x] Indexação (`src/rag_index.py`) e retriever (`src/rag_retriever.py`).
- [x] Pipeline RAG completo (`src/rag_coach.py`) com citações de arquivo e página.
- [x] Checkpoint: `tests/test_m02.py`, `docs/m02_rag.md` e push no GitHub.

### Módulo 03 — Agentes, Ferramentas e Avaliação (Concluído)
- [x] Ferramentas determinísticas (`src/coach_tools.py`).
- [x] Loop de agente com *tool calling* (`src/coach_agent.py`), validado acionando `estimate_1rm`, `search_training_docs` e `working_weight_from_1rm`.
- [x] Migração de `LocalHashEmbeddingFunction` para **`AzureEmbeddingFunction` (`text-embedding-3-small`)** e reindexação completa dos 6.290 chunks em `data/chroma/`.
- [x] Avaliação RAG (`src/rag_eval.py`): **4/4 (100%) de aprovação** e **100% de aderência de citação** (`data/eval_m03_rag.json`).
  - `rag_peaking_taper`: dist `0.3423` (PASS)
  - `rag_deadlift_fatigue`: dist `0.4303` (PASS)
  - `rag_westside_filter`: dist `0.4709` (PASS)
  - `rag_out_of_domain`: dist `0.772` — recusou responder corretamente por falta de evidência no contexto (PASS)
- [x] Testes (`pytest -q tests/test_m02.py tests/test_m03.py` — 7 passed), `docs/m03_agents_eval.md` e commit `5a6aed4` + atualização do `README.md`.

### Módulo 04 — API, Interface e Operação (Concluído)
- [x] API FastAPI + Swagger (`src/api.py` com `/health`, `/ask`, `/calc/1rm` e `/calc/working-weight`).
- [x] Histórico de conversa no agente por `session_id` em memória (`_SESSION_STORE`) e `history` explícito (`src/coach_agent.py` e `src/api.py`).
- [x] Observabilidade: logs estruturados em JSON (latência, ferramentas acionadas, status HTTP e erros).
- [x] Empacotamento: `Dockerfile` e `.dockerignore` (ignorando `.env`, `data/raw/` e `.venv/`).
- [x] Checkpoint: `tests/test_m04.py` (17 passed no conjunto `test_m01`–`test_m04`), `docs/m04_api.md`, `docs/postman_collection.json`, teste de fumaça ao vivo na API e atualização do `README.md`.

### Módulo 05 — Frontend Web React (Concluído)
- [x] CORS configurável em `src/api.py` via `CORS_ORIGINS` (`config/settings.py` e `.env.example`) + teste `test_cors_allows_configured_origin` (`tests/test_m04.py` — 18 passed).
- [x] Setup do projeto `frontend/` com React + Vite + TypeScript + Tailwind CSS v4 e `frontend/.env.example` (`VITE_API_URL`).
- [x] Cliente tipado (`frontend/src/api.ts`), chat multi-turno com `session_id` e `textarea` com `Shift+Enter` (`ChatPanel.tsx`), calculadoras de 1RM (fórmulas capitalizadas) e carga (`CalculatorsPanel.tsx`), e layout **PowerCoach Pro** com tema SBD Azul Marinho/Branco/Vermelho (`App.tsx`).
- [x] Build de produção validado (`npm run build` / `tsc -b && vite build`) e validado visualmente no navegador.
- [x] Persistência de sessões com **Redis** (`REDIS_URL`, `REDIS_SESSION_TTL_SECONDS`, fallback para memória) + teste unitário (`test_coach_agent_redis_session_persistence` — 19 passed no conjunto `test_m01`–`test_m04`).
- [x] Testes automatizados do frontend com **Vitest + React Testing Library** (`frontend/src/App.test.tsx` — 3 passed).
- [x] Orquestração Docker completa (`docker-compose.yml` com `redis`, `api` e `frontend/Dockerfile`), `docs/m05_frontend.md` e `docker compose config` validado.

---

## 5. Comandos Úteis
```powershell
# Reindexar PDFs de data/raw/ no ChromaDB com Azure embeddings
python -m src.rag_index

# Testar busca semântica (Retriever)
python -m src.rag_retriever

# Executar o agente com tool calling
python -m src.coach_agent

# Executar a API FastAPI (Swagger em http://127.0.0.1:8000/docs)
uvicorn src.api:app --reload

# Rodar avaliação RAG (gera data/eval_m03_rag.json)
python -m src.rag_eval

# Rodar testes automatizados
pytest -q tests\test_m01.py tests\test_m02.py tests\test_m03.py tests\test_m04.py
```

---

## 6. Planejamento Futuro — Melhorias Técnicas & Funcionalidades de Produto

Todos os módulos planejados (01 a 05), incluindo Redis, testes automatizados de backend/frontend e Docker Compose, estão concluídos e validados. Abaixo ficam os dois backlogs priorizados para evolução:

### 6.1. Melhorias Técnicas de AI Engineering (por prioridade)
1. **CI/CD com GitHub Actions (`.github/workflows/ci.yml`):** rodar automaticamente `pytest`, `npm test`, `npm run build` e `docker compose config` a cada push/PR.
2. **Streaming de Respostas (SSE):** enviar tokens em tempo real no `/ask` e renderizar progressivamente no `ChatPanel.tsx`.
3. **RAG Avançado (Busca Híbrida + Reranking):** combinar busca vetorial (Chroma) + busca lexical (BM25) com reranking dos trechos antes do LLM.
4. **Tracing / Observabilidade de LLM (Langfuse ou OpenTelemetry):** painel visual com tokens gastos, custo estimado por chamada e latência por etapa/tool.
5. **Guardrails de Entrada/Saída:** validação contra *prompt injection* e garantia de resposta dentro do domínio de treino/powerlifting.
6. **Orquestração com LangGraph (opcional para portfólio):** migrar/expor fluxo com grafo de estados e *checkpoints* caso queira destacar o framework.

### 6.2. Ideias de Funcionalidades de Produto (para sair do genérico)
1. **Wizard Inicial do Atleta (Onboarding para Periodização):**
   Coletar e persistir (Redis/perfil) os 10 dados essenciais do lifter antes ou junto do chat:
   1. Idade
   2. Peso corporal (e classe de peso, opcional)
   3. Nível de experiência no powerlifting (iniciante, intermediário, avançado)
   4. Histórico de lesões ou limitações físicas
   5. 1RM atual de Agachamento, Supino e Levantamento Terra (SBD)
   6. Frequência semanal disponível para treino (dias/semana)
   7. Objetivos específicos (força máxima, hipertrofia, preparação para competição, etc.)
   8. Tempo disponível até a próxima competição (se aplicável)
   9. Recuperação e capacidade de adaptação ao treino (sono, estresse, tolerância a volume)
   10. Equipamentos disponíveis e restrições médicas
2. **Injeção Automática do Perfil no Treinador:** enviar o perfil do wizard como contexto estruturado em todas as chamadas ao `/ask`, evitando que o usuário tenha que repetir seus 1RMs, lesões e rotina a cada pergunta.
3. **Gerador de Periodização Estruturada (Tabela/Exportável):** endpoint dedicado (`/program/generate`) usando *Structured Outputs* + RAG para gerar mesociclos reais (blocos de hipertrofia, força e *peaking*) com séries, reps, % de 1RM e RPE calculados com base nos 1RMs do atleta, exibidos em tabela visual no frontend (com opção de exportar CSV/Markdown).
4. **Calculadora de RPE / Back-off Sets & Estimativa de Openers:** complementar as calculadoras atuais com tabela RPE x %1RM e sugestão de tentativas (1ª, 2ª e 3ª pedidas) para campeonato.
5. **Check-in Semanal e Ajuste Dinâmico de Carga:** registro rápido de feedback pós-semana (fadiga, dor articular, reps cumpridas vs. planejadas) para o treinador ajustar volume/intensidade da semana seguinte.

---

## 7. Preferências de Colaboração
- Avançar passo a passo, mantendo os testes e a documentação sincronizados a cada módulo.
- Manter o `gpt-4.1-mini` no agente e o `text-embedding-3-small` nos embeddings (não alterar sem necessidade).
- Ao gerar comandos no Windows, usar sintaxe PowerShell.