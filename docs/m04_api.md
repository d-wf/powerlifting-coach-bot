# Módulo 04 — API, Interface e Operação

## O que foi implementado
1. **API com FastAPI + Swagger (`src/api.py`):**
   - `GET /health`: verificação de disponibilidade da API.
   - `POST /ask`: integração com `run_coach_agent`, validação Pydantic e suporte a contexto multi-turno.
   - `POST /calc/1rm`: cálculo multi-fórmula de 1RM reutilizando `estimate_1rm`.
   - `POST /calc/working-weight`: cálculo de carga percentual reutilizando `working_weight_from_1rm`.
   - Documentação interativa disponível em `/docs` e `/redoc`.
2. **Histórico de conversa (`src/coach_agent.py` e `src/api.py`):**
   - Suporte a `session_id` (armazenamento em memória por sessão via `_SESSION_STORE`) e `history` explícito (`list[ChatMessage]`) para manter contexto entre turnos.
3. **Observabilidade (`src/api.py` e `src/coach_agent.py`):**
   - Logs estruturados em JSON registrando requisições HTTP (`http_request`, `http_request_error`), execuções do agente (`agent_completed`, `agent_max_steps_reached`), ferramentas usadas, erros (`tool_execution_error`, `ask_coach_error`) e `latency_ms`.
4. **Empacotamento:**
   - `Dockerfile` e `.dockerignore` (ignorando `.env`, `data/raw/` e `.venv/`).

## Execução Local e Docker
```powershell
# Subir a API localmente
uvicorn src.api:app --reload

# Build e execução via Docker (passando variáveis via .env)
docker build -t powerlifting-coach-bot .
docker run --rm -p 8000:8000 --env-file .env powerlifting-coach-bot
```

## Checkpoint e Validação
- Suíte de testes automatizados em `tests/test_m04.py` utilizando `TestClient` do FastAPI.
- Coleção Postman pronta para importação em `docs/postman_collection.json`.
- Teste de fumaça ao vivo validado em `/health`, `/calc/1rm`, `/calc/working-weight` e `/ask` contra o Azure OpenAI.
