# Powerlifting Coach Bot

Assistente especializado em **powerlifting** (agachamento, supino e levantamento terra) construído com **Azure OpenAI** (`gpt-4.1-mini` + `text-embedding-3-small`), **RAG local com ChromaDB** e **agente com _tool calling_**.

## Arquitetura

- **LLM de chat/agente:** Azure OpenAI (`gpt-4.1-mini`)
- **Embeddings semânticos:** Azure OpenAI (`text-embedding-3-small`)
- **Vector Store:** ChromaDB local (`data/chroma/`, 6.290 chunks)
- **Ferramentas (_Tools_):** cálculo multi-fórmula de 1RM (`estimate_1rm`), carga por % de 1RM (`working_weight_from_1rm`) e busca nos documentos (`search_training_docs`)

## Progresso do Projeto

- **Módulo 01 — LLM Core:** setup seguro (`.env`), cliente resiliente, parâmetros/tokens, prompt engineering estruturado, _structured outputs_, memória de curto prazo na CLI e testes (`tests/test_m01.py`).
- **Módulo 02 — RAG Pipeline:** ingestão de PDFs com metadados (`src/rag_ingest.py`), _chunking_ (`src/rag_chunking.py`), indexação vetorial no Chroma (`src/rag_index.py`), _retriever_ (`src/rag_retriever.py`), coach com citações (`src/rag_coach.py`), documentação (`docs/m02_rag.md`) e testes (`tests/test_m02.py`).
- **Módulo 03 — Agentes, Ferramentas e Avaliação:** ferramentas determinísticas (`src/coach_tools.py`), loop de _tool calling_ (`src/coach_agent.py`), migração para embeddings semânticos `text-embedding-3-small` via Azure Foundry, avaliação RAG (`src/rag_eval.py` — 4/4, 100% de aderência de citação em `data/eval_m03_rag.json`), documentação (`docs/m03_agents_eval.md`) e testes (`tests/test_m03.py`).
- **Módulo 04 — API, Interface e Operação:** API FastAPI + Swagger (`src/api.py` com `/health`, `/ask`, `/calc/1rm`, `/calc/working-weight`), histórico de conversa por `session_id`/`history`, logs estruturados em JSON, `Dockerfile`/`.dockerignore`, coleção Postman (`docs/postman_collection.json`), documentação (`docs/m04_api.md`) e testes (`tests/test_m04.py`).
- **Módulo 05 — Frontend Web (PowerCoach Pro):** interface em React + Vite + TypeScript + Tailwind CSS (`frontend/`) com Wizard de atleta em 2 passos, chat multi-turno (`session_id`, `Shift+Enter`), renderização de planilhas e download em PDF (`jspdf`), feedback semanal obrigatório, limite gradual de 10 perguntas/24h, calculadoras de 1RM e carga percentual, persistência opcional com Redis (`REDIS_URL`), testes Vitest (`npm test`), Docker Compose (`docker-compose.yml`) e documentação (`docs/m05_frontend.md`).

## Configuração (.env)

Crie um arquivo `.env` na raiz do projeto com:

LLM_PROVIDER=azure
AZURE_OPENAI_ENDPOINT=https://seu-endpoint.services.ai.azure.com/
AZURE_OPENAI_API_KEY=sua_chave_aqui
AZURE_OPENAI_DEPLOYMENT=gpt-4.1-mini
AZURE_OPENAI_EMBEDDING_DEPLOYMENT=text-embedding-3-small
AZURE_OPENAI_API_VERSION=2024-10-21

## Como Executar

Reindexar PDFs de data/raw/ no ChromaDB com Azure embeddings:
python -m src.rag_index

Testar busca semântica (Retriever):
python -m src.rag_retriever

Executar o agente com tool calling:
python -m src.coach_agent

Executar a API FastAPI (Swagger em http://127.0.0.1:8000/docs):
uvicorn src.api:app --reload

Executar o Frontend Web (em outro terminal, após configurar frontend/.env):
cd frontend
npm run dev

Rodar avaliação RAG (gera data/eval_m03_rag.json):
python -m src.rag_eval

Rodar testes automatizados:
pytest -q tests\test_m01.py tests\test_m02.py tests\test_m03.py tests\test_m04.py tests\test_m05.py
cd frontend; npm test

Subir stack completa com Docker Compose (Redis + API + Frontend):
docker compose up --build
